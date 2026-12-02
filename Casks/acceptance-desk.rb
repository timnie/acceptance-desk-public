# frozen_string_literal: true

cask "acceptance-desk" do
  version "2026.12.02,2ecfe20"
  sha256 "04b61d60446f41b9f35b4f2278d7f800e12bc3eaf1c7a77800e7329f7b531b13"

  url "https://github.com/timnie/acceptance-desk-public/releases/download/workbench-preview-2ecfe20/Acceptance-Desk-macOS-arm64-2ecfe20-local-preview.dmg"
  name "Acceptance Desk"
  desc "Review AI edits to Chinese manuscripts"
  homepage "https://github.com/timnie/acceptance-desk-public"

  depends_on arch: :arm64

  app "AI 改稿验收台.app"
end
