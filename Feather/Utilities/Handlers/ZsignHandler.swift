//
//  ZsignHandler.swift
//  Feather
//
//  Created by samara on 17.04.2025.
//

import Foundation
import Zsign
import UIKit

final class ZsignHandler {
	var hadError: Error?
	
	private var _appUrl: URL
	private var _options: Options
	private var _certificate: CertificatePair?
	
	init(
		appUrl: URL,
		options: Options = OptionsManager.shared.options,
		cert: CertificatePair? = nil
	) {
		self._appUrl = appUrl
		self._options = options
		self._certificate = cert
	}
	
	func disinject() async throws {
		guard !_options.disInjectionFiles.isEmpty else {
			return
		}
		
		let bundle = Bundle(url: _appUrl)
		let execPath = _appUrl.appendingPathComponent(bundle?.exec ?? "").relativePath
		
		if !Zsign.removeDylibs(appExecutable: execPath, using: _options.disInjectionFiles) {
			throw SigningFileHandlerError.disinjectFailed
		}
	}
	
	func sign() async throws {
		guard let cert = _certificate else {
			throw SigningFileHandlerError.missingCertifcate
		}
		func failure(_ code: Int, _ message: String) -> NSError {
			NSError(domain: "IPAStore.Signing", code: code, userInfo: [NSLocalizedDescriptionKey: message])
		}
		guard let provision = Storage.shared.getFile(.provision, from: cert),
			let p12 = Storage.shared.getFile(.certificate, from: cert),
			FileManager.default.isReadableFile(atPath: provision.path),
			FileManager.default.isReadableFile(atPath: p12.path) else {
			throw failure(1, "Signing certificate or provisioning profile is missing. Re-import your authorized certificate pair in Settings.")
		}
		guard let profile = CertificateReader(provision).decoded else {
			throw failure(2, "The provisioning profile could not be read.")
		}
		guard profile.ExpirationDate > Date() else {
			throw failure(3, "The provisioning profile has expired.")
		}
		hadError = nil
		let success = Zsign.sign(
			appPath: _appUrl.path,
			provisionPath: provision.path,
			p12Path: p12.path,
			p12Password: cert.password ?? "",
			entitlementsPath: _options.appEntitlementsFile?.path ?? "",
			removeProvision: !_options.removeProvisioning,
			completion: { success in
				if !success {
					self.hadError = SigningFileHandlerError.signFailed
				}
			}
		)
		guard success, hadError == nil else {
			throw failure(4, "Zsign could not sign the app. Check that the certificate, password, provisioning profile and app identifier match.")
		}
		guard FileManager.default.fileExists(atPath: _appUrl.appendingPathComponent("_CodeSignature/CodeResources").path) else {
			throw failure(5, "Zsign did not produce a complete signature.")
		}
		if !_options.removeProvisioning {
			guard FileManager.default.fileExists(atPath: _appUrl.appendingPathComponent("embedded.mobileprovision").path) else {
				throw failure(6, "The signed app is missing its provisioning profile.")
			}
		}
	}

	func adhocSign() async throws {
		let _ = Zsign.sign(
			appPath: _appUrl.relativePath,
			entitlementsPath: _options.appEntitlementsFile?.path ?? "",
			adhoc: true,
			removeProvision: !_options.removeProvisioning,
			completion: { success in
				if !success {
					self.hadError = SigningFileHandlerError.signFailed
				}
			}
		)
	}
}
