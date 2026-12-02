# frozen_string_literal: true

cask "acceptance-desk" do
  version "2026.12.02,ee1c572"
  sha256 "d51cc6e4948428775ba662af70ffedcb218cb4dda6aabee7af989c2d74c30f6c"

  url "https://github.com/timnie/acceptance-desk-public/releases/download/review-performance-ee1c572/Acceptance-Desk-macOS-arm64-local-preview.dmg"
  name "Acceptance Desk"
  desc "Review AI edits to Chinese manuscripts"
  homepage "https://github.com/timnie/acceptance-desk-public"

  depends_on arch: :arm64

  app "AI 改稿验收台.app"
end
