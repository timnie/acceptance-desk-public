# frozen_string_literal: true

cask "acceptance-desk" do
  version "13"
  sha256 "ac4c5dae1f4a39a6de400f3ab4e814376ec79dfaea6f3c59e48013a568015c9f"

  url "https://github.com/timnie/acceptance-desk-public/releases/download/desktop-beta-20261130-build-#{version}/Acceptance-Desk-macOS-arm64-Build-#{version}.zip"
  name "Acceptance Desk"
  desc "Review AI edits to Chinese manuscripts"
  homepage "https://github.com/timnie/acceptance-desk-public"

  depends_on arch: :arm64

  app "AI 改稿验收台.app"
end
