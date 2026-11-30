# frozen_string_literal: true

cask "acceptance-desk" do
  version "13"
  sha256 "7dbd69b7eded9f2d5353c687ec6521751f47b8d9907b3ec2f3741a00e9a4e82e"

  url "https://github.com/timnie/acceptance-desk-public/releases/download/desktop-beta-20261130-build-#{version}/Acceptance-Desk-macOS-arm64-Build-#{version}.zip"
  name "Acceptance Desk"
  desc "Review AI edits to Chinese manuscripts"
  homepage "https://github.com/timnie/acceptance-desk-public"

  depends_on arch: :arm64

  app "AI 改稿验收台.app"
end
