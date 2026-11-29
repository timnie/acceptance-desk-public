cask "acceptance-desk" do
  version "11"
  sha256 "409df158fd0acc1c47b59891dbc8ea7db0670af981a001ba894f9b334c09e5cd"

  url "https://github.com/timnie/acceptance-desk-public/releases/download/desktop-beta-20261129-build-#{version}/Acceptance-Desk-macOS-arm64-Build-#{version}.zip"
  name "Acceptance Desk"
  desc "Review AI edits to Chinese manuscripts"
  homepage "https://github.com/timnie/acceptance-desk-public"

  depends_on arch: :arm64

  app "AI 改稿验收台.app"
end
