# frozen_string_literal: true

cask "acceptance-desk" do
  version "12"
  sha256 "74bdd36a8ffaedb54fb74f5c47ef91ca300ece8aa0e2ab3fe4aeb732df7479eb"

  url "https://github.com/timnie/acceptance-desk-public/releases/download/desktop-beta-20261129-build-#{version}/Acceptance-Desk-macOS-arm64-Build-#{version}.zip"
  name "Acceptance Desk"
  desc "Review AI edits to Chinese manuscripts"
  homepage "https://github.com/timnie/acceptance-desk-public"

  depends_on arch: :arm64

  app "AI 改稿验收台.app"
end
