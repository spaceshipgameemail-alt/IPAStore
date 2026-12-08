//
//  InstallPreview.swift
//  Feather
//
//  Created by samara on 22.04.2025.
//

import SwiftUI
import NimbleViews
import IDeviceSwift
import OSLog

// MARK: - View
struct InstallPreviewView: View {
	@Environment(\.dismiss) var dismiss

	@AppStorage("Feather.useShareSheetForArchiving") private var _useShareSheet: Bool = false
	@State private var showOTAConsent = false
	@State private var otaToken = ""
	@AppStorage("IPAStore.otaURL") private var otaURL = ""
	@State private var progressTask: Task<Void, Never>?
	
	var app: AppInfoPresentable
	@StateObject var viewModel: InstallerStatusViewModel
	
	@State var isSharing: Bool
	
	init(app: AppInfoPresentable, isSharing: Bool = false) {
		self.app = app
		self.isSharing = isSharing
		let viewModel = InstallerStatusViewModel(isIdevice: false)
		self._viewModel = StateObject(wrappedValue: viewModel)
	}
	
	// MARK: Body
	var body: some View {
		let cornerRadius = {
			if #available(iOS 26.0, *) {
				28.0
			} else {
				10.5
			}
		}()
		
		ZStack {
			InstallProgressView(app: app, viewModel: viewModel)
			_status()
			_button()
		}
		.frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .center)
		.background(Color(UIColor.secondarySystemBackground))
		.cornerRadius(cornerRadius)
		.padding()
		.alert("IPAStore OTA", isPresented: $showOTAConsent) {
			TextField("HTTPS server URL", text: $otaURL)
			SecureField("OTA access token", text: $otaToken)
			Button("Upload and install") { _install() }
			Button("Cancel", role: .cancel) { dismiss() }
		} message: {
			Text("Your signed IPA will be uploaded to your configured server and temporarily available to anyone with its private link. Use only apps you are authorized to distribute. Signing certificates and passwords are not uploaded.")
		}
		.onAppear { if isSharing { _install() } else { showOTAConsent = true } }
		
		#if !targetEnvironment(macCatalyst)
		.onAppear {
			BackgroundAudioManager.shared.start()
		}
		#endif
		
		.onDisappear {
			progressTask?.cancel()
			progressTask = nil
			
			#if !targetEnvironment(macCatalyst)
			BackgroundAudioManager.shared.stop()
			#endif
		}
	}
	
	@ViewBuilder
	private func _status() -> some View {
		Label(viewModel.statusLabel, systemImage: viewModel.statusImage)
			.padding()
			.labelStyle(.titleAndIcon)
			.frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .bottomLeading)
			.animation(.smooth, value: viewModel.statusImage)
	}
	
	@ViewBuilder
	private func _button() -> some View {
		ZStack {
			if viewModel.isCompleted {
				Button {
					UIApplication.openApp(with: app.identifier ?? "")
				} label: {
					NBButton("Open", systemImage: "", style: .text)
				}
				.padding()
				.compatTransition()
			}
		}
		.frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .bottomTrailing)
		.animation(.easeInOut(duration: 0.3), value: viewModel.isCompleted)
	}
	
	private func _install() {
		guard isSharing || app.identifier != Bundle.main.bundleIdentifier! else {
			UIAlertController.showAlertWithOk(
				title: .localized("Install"),
				message: .localized("You cannot update ‘%@‘ with itself, please use an alternative tool to update it.", arguments: Bundle.main.name)
			)
			return
		}
				
		Task.detached {
			do {
				let handler = await ArchiveHandler(app: app, viewModel: viewModel)
				try await handler.move()
				
				let packageUrl = try await handler.archive()
				
				if await !isSharing {
					let endpoint = try await uploadForOTA(packageUrl)
					await MainActor.run {
						otaToken = ""
						viewModel.status = .installing
						UIApplication.shared.open(endpoint)
					}
					if let identifier = await app.identifier {
						let task = await startInstallProgressPolling(bundleID: identifier, viewModel: viewModel)
						await MainActor.run { progressTask = task }
					}
				} else {
					let package = try await handler.moveToArchive(packageUrl, shouldOpen: !_useShareSheet)
					
					if await !_useShareSheet {
						await MainActor.run {
							dismiss()
						}
					} else {
						if let package {
							await MainActor.run {
								dismiss()
								UIActivityViewController.show(activityItems: [package])
							}
						}
					}
				}
			} catch {
				await progressTask?.cancel()
				
				await MainActor.run {
					UIAlertController.showAlertWithOk(
						title: .localized("Install"),
						message: String(describing: error),
						action: {
							HeartbeatManager.shared.start(true)
							dismiss()
						}
					)
				}
			}
		}
	}
	
	@MainActor
	private func uploadForOTA(_ file: URL) async throws -> URL {
		struct Reply: Decodable { let manifestURL: URL }
		guard let base = URL(string: otaURL.trimmingCharacters(in: .whitespacesAndNewlines)),
			base.scheme == "https", base.host != nil, base.user == nil, base.password == nil,
			!otaToken.isEmpty else {
			throw NSError(domain: "IPAStore OTA", code: 1, userInfo: [NSLocalizedDescriptionKey: "Set your HTTPS OTA server and access token."])
		}
		var request = URLRequest(url: base.appendingPathComponent("v1/packages"))
		request.httpMethod = "POST"
		request.setValue("application/octet-stream", forHTTPHeaderField: "Content-Type")
		request.setValue("Bearer " + otaToken, forHTTPHeaderField: "Authorization")
		request.timeoutInterval = 180
		let (data, response) = try await URLSession.shared.upload(for: request, fromFile: file)
		guard let http = response as? HTTPURLResponse, http.statusCode == 201 else {
			throw NSError(domain: "IPAStore OTA", code: 2, userInfo: [NSLocalizedDescriptionKey: "Server rejected the upload. Verify token, package size and authorized signature."])
		}
		let reply = try JSONDecoder().decode(Reply.self, from: data)
		guard reply.manifestURL.scheme == "https", reply.manifestURL.host == base.host else {
			throw NSError(domain: "IPAStore OTA", code: 3, userInfo: [NSLocalizedDescriptionKey: "Invalid manifest URL."])
		}
		var components = URLComponents()
		components.scheme = "itms-services"
		components.host = ""
		components.queryItems = [URLQueryItem(name: "action", value: "download-manifest"), URLQueryItem(name: "url", value: reply.manifestURL.absoluteString)]
		guard let result = components.url else { throw URLError(.badURL) }
		return result
	}

	private func startInstallProgressPolling(
		bundleID: String,
		viewModel: InstallerStatusViewModel
	) -> Task<Void, Never> {

		Task.detached(priority: .background) {
			var hasStarted = false

			while !Task.isCancelled {
				let rawProgress = await UIApplication.installProgress(for: bundleID) ?? 0.0

				if rawProgress > 0 {
					hasStarted = true
				}

				let progress = await hasStarted
					? _normalizeInstallProgress(rawProgress)
					: 0.0

				Logger.misc.info("Install progress for \(bundleID): \(progress)")

				await MainActor.run {
					viewModel.installProgress = progress
				}

				if hasStarted && rawProgress == 0 {
					await MainActor.run {
						viewModel.installProgress = 1.0
						viewModel.status = .completed(.success(()))
					}
					break
				}

				try? await Task.sleep(nanoseconds: 1_000_000_000) // 1 second
			}
		}
	}

	private func _normalizeInstallProgress(_ rawProgress: Double) -> Double {
		min(1.0, max(0.0, (rawProgress - 0.6) / 0.3))
	}
}
