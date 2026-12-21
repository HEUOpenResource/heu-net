# HEU VPN 校园访问 · Linux 非官方启动器

在校外访问哈尔滨工程大学的校内网页。登录后会打开独立的浏览器窗口，首页提供网上办事中心、校园信息门户、图书馆、邮箱、PPT 模板和学校官网入口，也可以直接在地址栏输入校内网址。日常浏览器、SSH 和其他应用仍使用原有网络。

[下载 Linux amd64 安装包和校验文件](https://github.com/HEUOpenResource/heu-net/releases/tag/heu-vpn-v0.1.0) · [学校 VPN 使用说明](https://nic.hrbeu.edu.cn/info/1004/1451.htm)

**证书提示**　测试时，curl 访问 VPN 网关曾报告 `EE certificate key too weak`。TopSAP 登录成功不能证明它已验证网关身份。如果遇到证书警告，请退出，不要跳过校验或继续输入密码。

## 运行要求

| 项目 | 需要具备的条件 | 已验证的环境 |
| --- | --- | --- |
| 系统 | amd64（x86_64）Linux，浏览器模式需要图形桌面 | Ubuntu 24.04.5 LTS，Linux 6.8.0-136-generic |
| 本机程序 | Python 3.8 及以上、curl、CA 证书、交互式终端 | 系统 Python 3.12.3、curl 8.5.0、GNOME Terminal |
| 容器 | 本地 Docker Engine 和 CLI，当前用户可访问 `/var/run/docker.sock`，能构建镜像 | Docker CE 29.10.2，Buildx 0.39.1 |
| 网络 | 有 `/dev/net/tun`，允许容器使用 NET_ADMIN 和桥接网络，可连接学校网关 | 容器内 Debian Bookworm，TopSAP 3.5.2.36.2 |
| 浏览器 | Chrome、Chromium、Edge 或 Firefox，纯代理模式不需要浏览器 | 本地导航页已在 Chrome 159、Edge 159、Firefox 161 打开 |
| 身份 | 本人有校外访问权限的学校统一身份认证账号 | 已测试口令登录和模板页访问 |

右栏记录了各项测试的环境，未覆盖所有浏览器和校内系统的组合。尚未验证其他发行版、Chromium 或其他认证方式。当前包不支持 ARM64、远程 Docker 或仅提供其他 socket 的 Docker 环境。浏览器需要另行安装。Docker 权限很高，请先了解 [Docker 官方权限说明](https://docs.docker.com/engine/install/linux-postinstall/)。启动器不会替你修改用户组、socket 权限或系统代理。

## 安装与使用

先从上方下载同一版本的两个文件。在包含 DEB 和配套 SHA-256 文件的目录里执行以下命令。请先看 APT 列出的依赖变更。若没有安装 Docker，APT 可能会安装 Docker 服务及相关依赖。

```bash
sha256sum --check heu-vpn-launcher_0.1.0_amd64.deb.sha256
sudo apt install ./heu-vpn-launcher_0.1.0_amd64.deb
heuvpn --doctor
heuvpn
```

也可以从应用菜单打开 **HEU VPN 校园访问（非官方）**。请以普通用户启动。仅使用源代码时，在项目目录中用 `./heuvpn` 代替 `heuvpn` 即可。

1. `heuvpn --doctor` 检查本机环境，不下载、不构建、不登录。若 Docker 检查失败，先用普通用户执行 `docker --host unix:///var/run/docker.sock version` 核对服务状态和访问权限。
2. 缺少镜像时，启动器从 GitHub 公开存档下载约 41 MB 的 TopSAP 原包，校验后在本机构建镜像。首次构建还需访问 Docker Hub 和 Debian 软件源。无需 GitHub 账号或 Python 第三方库。安装 DEB 本身不会下载 TopSAP。
3. 启动器预填 `heuvpn.hrbeu.edu.cn:27430` 并选择口令模式。在本机 TopSAP 提示下输入账号和密码。请勿把密码或验证码发给他人。按 Ctrl+C 可取消。
4. 在校园访问首页选择网站。首页是本地文件，打开首页不代表所有学校网站都能访问。完成下载后关闭本次打开的全部独立窗口，启动器会尝试注销、移除容器并删除临时浏览器配置。请遵守[学校使用规范](https://nic.hrbeu.edu.cn/info/1004/1451.htm)。

### 选择浏览器或使用其他工具

默认优先选择系统设置中支持的浏览器，无法识别时依次查找 Chrome、Chromium、Edge 和 Firefox。需要指定浏览器时，选择以下任一命令。

```bash
heuvpn --browser firefox
heuvpn --browser edge
heuvpn --browser chrome
heuvpn --browser chromium
```

如果只想给其他工具使用，可运行 `heuvpn --proxy-only`。登录后终端会显示本机 HTTP 代理地址。保持终端打开，把这个地址作为单次请求的代理参数，例如 `curl --proxy http://127.0.0.1:端口 https://www.hrbeu.edu.cn/`，把“端口”换成实际数字。不要公开转发代理或共享校园账号。回到终端按回车即可断开。普通浏览器模式也显示同一地址，仅在本次窗口运行期间有效。

可选的 `heuvpn --check` 会构建所需镜像，走到用户名提示，再检查临时代理能否访问学校官网、能否拒绝其他域名。它不验证真实登录或隧道内网页访问。正常登录不会自动请求模板站。

## 工作原理与限制

```mermaid
flowchart TB
    subgraph host["Linux 桌面"]
        Python["heuvpn · Python 启动器"]
        Chrome["独立浏览器或指定代理的工具"]
        subgraph container["临时 Docker 容器"]
            CLI["Expect → TopSAP 命令行"]
            Proxy["Tinyproxy · 仅允许学校域名"]
            Tunnel["tun0 · MTU ≤ 1280"]
        end
    end
    Python -.->|启动并交给用户登录| CLI
    CLI -.->|认证| GW["学校 VPN 网关"]
    CLI -.->|建立隧道| Tunnel
    Python -.->|隧道就绪后提供代理| Chrome
    Chrome -->|本机回环端口| Proxy
    Proxy -->|校内网页请求| Tunnel
    Tunnel --> GW
    GW --> Sites["校内网站"]
```

虚线表示启动和登录，实线表示访问校内网站时的请求方向。Python 负责安排启动顺序，浏览器发出的网页请求由代理和 VPN 客户端转发。日常浏览器没有配置这个代理，仍按原来的网络设置访问。

- **Python 启动器**负责环境检查、构建、启动和清理。Docker 在独立网络中运行天融信的闭源 TopSAP 命令行程序。Shell 管理服务生命周期，Expect 填写公开网关和登录模式，后续输入交给 TopSAP。
- **浏览器访问**通过临时容器中的 Tinyproxy，主机只在 `127.0.0.1` 映射随机端口。代理允许 `hrbeu.edu.cn` 及子域名，HTTPS CONNECT 限 443。依赖外部域名或特殊端口的网页可能无法完整加载。其他本地进程也可能连接回环端口，请避免使用共享电脑。
- **账户信息**不写入启动器的配置、命令行或环境变量。容器不挂载宿主目录，Docker 日志驱动关闭。未审计闭源客户端内部存储或证书校验行为。反馈问题前请遮盖学号、密码、验证码和个人信息。
- **登录成功但网页超时**。2026 年 12 月 21 日测试时，隧道 MTU 为 1500，curl 返回 HTTP 200，Chrome 只得到空白文档。同一次连接中将 MTU 调到 1280 后，用户刷新确认看到模板页。程序现在仅限制临时容器内的 `tun0`，已有更小值时不调大。不同网络和站点的表现可能不同。
- **域名提示**。旧版 TopSAP 可能打印 `is invalid IPv4`。实测这条提示后仍能解析域名并成功登录。以登录结果、隧道地址和页面为准。遇到证书警告应停止。

## 来源、重建和卸载

网关来自[学校发布的 macOS 安装包](https://meetingx.hrbeu.edu.cn/HeuVPN.pkg)，接入方式参考[校友记录](https://github.com/wenhuahuo/heu-vpn-clash)。测试时，[天融信下载页](https://app.topsec.com.cn/)提供的 Linux 3.6.3.33.2.22375 amd64 DEB 没有独立的 topvpn 命令，旧版直链返回 404。

这个启动器的 DEB **不含 TopSAP、浏览器或容器镜像**。首次构建使用 [libra146/docker-topsap 中的固定版本存档](https://github.com/libra146/docker-topsap/blob/a0de5fed25bd98fd16cc052403e543a6eaefc02d/TopSAP-3.5.2.36.2-x86_64.deb)。本地和 Dockerfile 均验证 SHA-256，随后只提取命令行组件，不执行厂商桌面安装脚本。固定摘要可识别内容变化，不能替代厂商签名。下载失败时，可用 `heuvpn --check --deb /路径/TopSAP-3.5.2.36.2-x86_64.deb` 提供同一原包。此处的 `--deb` 参数接收厂商原包，不要传入启动器自身的 DEB。

```text
TopSAP SHA-256  23ce7da1529aee7dd518866fceed21d1b617185836ee3c5de461ec9d7ed8fb21
```

卸载时先关掉独立窗口，再运行 `sudo apt remove heu-vpn-launcher`。APT 会移除启动器、文档和菜单项。Docker 镜像、构建缓存、已下载的资料和其他软件独立保留。用 `docker image ls heu-vpn-local` 核对后，可按具体标签执行 `docker image rm heu-vpn-local:标签`。请勿对共享 Docker 环境执行全局清理。

## 从源码打包

使用 Python 3、dpkg-deb 和 desktop-file-utils，无需 root、Docker 或网络。在源码目录执行以下命令，产物位于 `dist/`。

```bash
python3 -B -m unittest -v
python3 -B packaging/build.py
```

启动器沿用本仓库的 MIT 许可，第三方程序遵循各自的许可。DEB 未签名。仓库的 GitHub Actions 在 PR 中执行离线测试和打包，无需校园账号。发布标签使用 `heu-vpn-v版本号`。维护者在本机验收 DEB 后，将对应的 SHA-256 校验文件保存为 `packaging/verified.sha256`。标签构建只有在摘要与验收记录一致时才会创建 Release 草稿。此校验覆盖启动器 DEB，首次运行下载的容器基础镜像和 Debian 依赖会随时间更新。
