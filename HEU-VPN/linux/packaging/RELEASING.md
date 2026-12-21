# Linux 启动器发布说明

以 `0.1.0` 为例。源码在 `HEU-VPN/linux/`，工作流在仓库根目录的 `.github/workflows/heu-vpn.yml`。每次发布只对应一个版本标签和一份经过验收的 DEB。

## 1. 在 Linux 电脑上验收

在 `HEU-VPN/linux/` 中运行单元测试和构建命令。按照 README 安装生成的包，确认导航页、常用网站、下载和断开连接正常。测试者自行在本机登录。CI 不接收校园账号、密码或验证码。

```bash
python3 -B -m unittest -v
python3 -B packaging/build.py
cd dist
sha256sum --check heu-vpn-launcher_0.1.0_amd64.deb.sha256
```

验收通过后，在 `dist/` 中将该包的校验文件复制到源码目录。

```bash
cp heu-vpn-launcher_0.1.0_amd64.deb.sha256 ../packaging/verified.sha256
```

将源码和这份验收记录一起提交 PR。不要提交 `dist/`、厂商安装包、个人配置或测试时下载的校园资料。PR 的 CI 只生成临时构建产物。若评审期间改动了包内容，请重新验收；不要用 CI 生成的摘要替换本地验收记录来消除差异。

## 2. 合并后创建版本标签

先确认 PR 已合并、主分支构建通过，并确定要发布的合并提交。在 GitHub 仓库的 Tags 页面核对同名标签尚不存在。建议用仓库规则将 `heu-vpn-v*` 标签的管理权限限制给发布维护者。

在仓库内执行以下命令，按提示粘贴已确认的完整合并提交 SHA。仅在决定发布时执行。

```bash
git fetch origin main
read -r -p '合并提交 SHA  ' commit
git merge-base --is-ancestor "$commit" origin/main &&
  git tag -a heu-vpn-v0.1.0 "$commit" -m 'HEU VPN Linux 0.1.0' &&
  git push origin refs/tags/heu-vpn-v0.1.0
```

GitHub Actions 会重新打包并核对版本号、文件名和 `packaging/verified.sha256`。检查失败会阻止工作流创建草稿。摘要不同时，先比较打包工具版本和包内容，不能假定两个同名文件相同。

## 3. 核对并发布草稿

在 Actions 中检查该标签的构建及草稿任务。在 Releases 中打开对应草稿，确认目标提交、使用说明、限制、DEB 和 SHA-256 文件。将草稿中的 DEB 下载至空目录，用**已审查的源码**中的 `packaging/verified.sha256` 再核对一遍。点击 **Publish release** 后，普通用户即可下载正式包。

GitHub 自动附加的 Source code 压缩包是仓库源码快照。用户安装启动器应选择 `heu-vpn-launcher_0.1.0_amd64.deb`。发布后如需修复，升级版本号并重复上述流程，避免替换同一版本的文件。
