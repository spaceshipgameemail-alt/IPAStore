import SwiftUI
import NimbleViews

struct InstallationView: View {
    @AppStorage("IPAStore.otaURL") private var otaURL = ""
    var body: some View {
        NBList(.localized("Installation")) {
            Section("IPAStore OTA") {
                TextField("HTTPS server URL", text: $otaURL)
                    .keyboardType(.URL)
                    .textInputAutocapitalization(.never)
                    .autocorrectionDisabled()
                Text("Install authorized signed apps through your own HTTPS OTA service. An upload token is requested at installation time.")
                    .foregroundStyle(.secondary)
            }
        }
    }
}
