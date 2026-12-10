//
//  TabEnum.swift
//  feather
//
//  Created by samara on 22.03.2025.
//

import SwiftUI
import CoreData
import NimbleViews

enum TabEnum: String, CaseIterable, Hashable {
	case store
	case sources
	case library
	case settings
	case certificates
	
	var title: String {
		switch self {
		case .store: return .localized("Store")
		case .sources:     	return .localized("Sources")
		case .library: 		return .localized("Library")
		case .settings: 	return .localized("Settings")
		case .certificates:	return .localized("Certificates")
		}
	}
	
	var icon: String {
		switch self {
		case .store: return "bag"
		case .sources: 		return "globe.desk"
		case .library: 		return "square.grid.2x2"
		case .settings: 	return "gearshape.2"
		case .certificates: return "person.text.rectangle"
		}
	}
	
	@ViewBuilder
	static func view(for tab: TabEnum) -> some View {
		switch tab {
		case .store: IPAStoreBrowseView()
		case .sources: SourcesView()
		case .library: LibraryView()
		case .settings: SettingsView()
		case .certificates: NBNavigationView(.localized("Certificates")) { CertificatesView() }
		}
	}
	
	static var defaultTabs: [TabEnum] {
		return [
			.store,
			.sources,
			.library,
			.certificates,
			.settings
		]
	}
	
	static var customizableTabs: [TabEnum] {
		return []
	}
}

 
// MARK: - Store: searchable catalog across all configured repositories.
private struct IPAStoreBrowseView: View {
    @StateObject private var viewModel = SourcesViewModel.shared
    @State private var showingAddSource = false
    @FetchRequest(
        entity: AltSource.entity(),
        sortDescriptors: [NSSortDescriptor(keyPath: \AltSource.name, ascending: true)],
        animation: .snappy
    ) private var sources: FetchedResults<AltSource>

    var body: some View {
        NBNavigationView(.localized("Store")) {
            if sources.isEmpty {
                VStack(spacing: 16) {
                    Image(systemName: "bag")
                        .font(.system(size: 44))
                        .foregroundStyle(.secondary)
                    Text(.localized("No Repositories")).font(.headline)
                    Text(.localized("Get started by adding your first repository."))
                        .foregroundStyle(.secondary)
                        .multilineTextAlignment(.center)
                    Button(.localized("Add Source")) {
                        showingAddSource = true
                    }
                    .buttonStyle(.borderedProminent)
                }
                .padding()
                .frame(maxWidth: .infinity, maxHeight: .infinity)
            } else {
                SourceAppsView(object: Array(sources), viewModel: viewModel)
                    .id(Array(sources))
            }
        }
        .sheet(isPresented: $showingAddSource) { SourcesAddView() }
        .task(id: Array(sources)) {
            await viewModel.fetchSources(sources)
        }
    }
}
