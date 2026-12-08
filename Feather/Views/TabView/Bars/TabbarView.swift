//
//  TabbarView.swift
//  feather
//
//  Created by samara on 23.03.2025.
//

import SwiftUI

struct TabbarView: View {
	@State private var selectedTab: TabEnum = .sources

	var body: some View {
		TabView(selection: $selectedTab) {
			ForEach(TabEnum.defaultTabs, id: \.hashValue) { tab in
				TabEnum.view(for: tab)
					.tabItem {
						Label(tab.title, systemImage: tab.icon)
					}
					.tag(tab)
					.toolbarBackground(Color(red: 0.83, green: 0.62, blue: 0.19).opacity(0.20), for: .tabBar)
					.toolbarBackground(.visible, for: .tabBar)
			}
		}
		.tint(Color(red: 0.83, green: 0.62, blue: 0.19))
	}
}
