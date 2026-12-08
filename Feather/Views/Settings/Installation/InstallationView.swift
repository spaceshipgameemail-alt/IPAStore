import SwiftUI
import NimbleViews

struct InstallationView: View {
    var body: some View {
        NBList(.localized("Installation")) {
            Section("IPAStore Local") {
                Label("On-device installation", systemImage: "iphone")
                Text("Signed apps are installed through the local HTTPS server. No external server address or upload token is required.")
                    .foregroundStyle(.secondary)
                Button(.localized("Update SSL Certificates"), systemImage: "arrow.down.doc") {
                    FR.downloadSSLCertificates(from: "https://backloop.dev/pack.json") { success in
                        DispatchQueue.main.async {
                            UIAlertController.showAlertWithOk(
                                title: .localized("SSL Certificates"),
                                message: success ? .localized("Certificates updated successfully.") : .localized("Failed to download, check your internet connection and try again.")
                            )
                        }
                    }
                }
            }
        }
    }
}
