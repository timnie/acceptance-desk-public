# AI 改稿验收台 macOS 桌面版

在 Apple 芯片 Mac 上，打开正式版 DMG，把「AI 改稿验收台」拖到「应用程序」，再从「应用程序」启动。每次交付请传输完整 DMG。首次使用会显示教程，之后也能在导入页通过「新手教程」重看。关闭最后一个窗口或按 ⌘Q 会等待保存审阅进度。

文稿、编辑草稿和会话身份保存在当前用户的 `~/Library/Application Support/AI 改稿验收台/`。桌面升级沿用该目录。旧浏览器版可用「导出 → 下载进度文件」保存 JSON，在新应用导入同一对文稿后通过「进度与恢复」加载。

## 在 Apple 芯片 Mac 上构建

```sh
UV_PROJECT_ENVIRONMENT=build/desktop/venv312 uv sync --locked --python 3.12 --no-dev --no-install-project --extra web --group desktop
build/desktop/venv312/bin/python -m PyInstaller --noconfirm --distpath dist --workpath build/desktop/frozen desktop/workbench.spec
build/desktop/venv312/bin/python -m desktop.package_app 'dist/AI 改稿验收台.app' dist/Acceptance-Desk-local-preview.dmg --local-preview
```

本机预览使用临时签名。在本机构建出的 `dist/AI 改稿验收台.app` 上验证功能。验收可用 `ACCEPTANCE_DESK_DESKTOP_PROFILE` 指定空的专用存储目录。

## 正式分发

在发布 Mac 的钥匙串里配置 Developer ID Application 证书和 `notarytool` 配置。将 `ACCEPTANCE_DESK_SIGN_IDENTITY` 设为该证书的完整名称，重新运行上面的 PyInstaller 命令，随后执行：

```sh
build/desktop/venv312/bin/python -m desktop.package_app 'dist/AI 改稿验收台.app' dist/Acceptance-Desk-arm64.dmg \
  --identity "$ACCEPTANCE_DESK_SIGN_IDENTITY" --notary-profile acceptance-desk
```

打包命令会检查应用签名、签署并公证 DMG、附加公证票据，最后只读挂载并重新校验 Gatekeeper 和应用签名。所有检查通过后才生成目标文件并打印 SHA-256。

发布前在另一台 Apple 芯片 Mac 下载同一份 DMG，核对 SHA-256，按安装步骤双击启动并打开内置示例。[Apple 公证说明](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution)

## 2026-11-19 历史 Beta 成品验收

本机为 arm64、macOS 27.0.1。使用 Python 3.15.2、NiceGUI 4.0.0、PyInstaller 6.22.3、pywebview 6.2.1、PyObjC 13.0。使用当前登录账户中的隔离测试目录，材料为仓库的虚构长文。

| 项目 | 实测结果 |
|---|---|
| 启动与端口 | 应用从含中文和空格的路径独立启动。占用原工作台的 8780 端口后仍可启动，重复打开只保留一个工作台服务。进程限制为仅能连接本机时仍可恢复文稿和计算模型建议。 |
| 模型 | 长文共 13 处修改。桌面版显示的建议顺序为 2、3、5、8、9、10、11、12、13，与原 Beta 一致。移走测试包中的模型和改写其内容，分别得到缺失和校验失败的可见提示。 |
| 保存与退出 | 采用、保留、自行编辑、退出前输入的中文备注、编辑草稿、当前修改位置、视图和筛选均已复核。测试覆盖红色关闭按钮、⌘Q、已保存后强制退出、换路径和替换应用。退出后端口释放。 |
| 异常写入与关闭保存 | 将测试存储目录设为只读后，退出被阻止。恢复目录写权限后可重试成功。关闭本机保存再重开时，应用显示空载入页。 |
| 导出与重新导入 | 保存合并草稿、审阅记录、修改意见和进度 JSON。前三份的文本依次与核心导出结果核对，时间字段使用导出文件记录的时间。最终进度 JSON 用原生文件选择框重新载入后恢复了 3/13 条决定。 |
| 回归测试 | 本机 Python 测试 1002 项通过。9 项因缺少可选 NLI/BGE 大模型权重跳过。桌面版要求的 run03 模型已用真实数值文件单独验收。 |

本次验证覆盖当前 Mac 的本地运行。独立系统账户、Intel 芯片、Developer ID 分发和 Apple 公证尚未验收。
