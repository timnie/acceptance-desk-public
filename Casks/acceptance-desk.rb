# frozen_string_literal: true

cask "acceptance-desk" do
  version "13"
  sha256 "cabf2d244dc1268766b38cca80633f271c40fac0cde909e39e3b020c716dec18"

  url "https://github.com/timnie/acceptance-desk-public/releases/download/desktop-beta-20261130-build-#{version}/Acceptance-Desk-macOS-arm64-Build-#{version}.zip"
  name "Acceptance Desk"
  desc "Review AI edits to Chinese manuscripts"
  homepage "https://github.com/timnie/acceptance-desk-public"

  depends_on arch: :arm64

  app "AI 改稿验收台.app"
end
