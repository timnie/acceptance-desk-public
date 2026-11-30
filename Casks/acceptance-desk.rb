# frozen_string_literal: true

cask "acceptance-desk" do
  version "13"
  sha256 "76f3fdf718434581750993680eed36e842b525a6e2b81282281368674d52d42e"

  url "https://github.com/timnie/acceptance-desk-public/releases/download/desktop-beta-20261130-build-#{version}/Acceptance-Desk-macOS-arm64-Build-#{version}.zip"
  name "Acceptance Desk"
  desc "Review AI edits to Chinese manuscripts"
  homepage "https://github.com/timnie/acceptance-desk-public"

  depends_on arch: :arm64

  app "AI 改稿验收台.app"
end
