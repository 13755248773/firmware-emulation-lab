# Embedded Firmware Lab（中文说明）

**品牌无关的嵌入式固件提取、二层 QEMU 仿真与漏洞 PoC 验证方法论/工具包。**

[English README](README.md) · [文档索引](docs/) · [Agent Skill](SKILL.md)

> **仅限授权测试。** 只用于你拥有或获得明确书面授权的设备；面向安全研究、CTF 和防御验证。
> 本仓库不包含任何厂商固件、密钥、凭据或具体目标的利用地址；示例 profile 是合成的。

## 这个项目解决什么问题

嵌入式固件研究经常不是败在漏洞本身，而是败在环境：

- 固件是加密/多级容器（LZ4、cpio、SquashFS、UBI/JFFS2、厂商 flash 布局）。
- 目标服务运行在厂商 QEMU 或自定义 RTOS/loader 里，不在宿主内核下。
- guest 的串口/console、宿主侧命令读取器、网络 tap、校验和、预热时序都要自己重建。
- 换一个 build，地址、padding、shellcode 寻址方式或运行时布局就变，PoC 静默失效。

本仓库把一套经过授权的私有研究流程抽象成**profile 驱动、品牌无关**的工具包：不提供
具体目标的成品 exploit，但提供搭 lab、做验证、避免自欺的模板和检查表。

## 架构

```
分析主机 (Kali/Ubuntu)
   │ SSH / 本地端口转发
   ▼
一层 Linux VM
   ├─ 厂商 QEMU / user-mode 仿真 / 直接内核启动
   ├─ bridge + tap
   ├─ 串口命令桥
   └─ 校验和 / marker harness
   │
   ▼
二层 guest 固件
   └─ 原生 binary / RTOS / Web 栈 / 厂商设备
```

- **一层**是消耗品 Linux VM，运行厂商 runtime 和宿主侧 harness。
- **二层**是 guest 固件本身，是真正的目标。
- 一次只跑一个 guest；bridge、tap、端口、共享内存、日志按目标命名。
- 关键原则：**guest 证据决定漏洞是否成立；宿主侧 shell 只是拿到之后的结果**。

## 快速开始

```bash
git clone https://github.com/<your-org>/firmware-emulation-lab.git
cd firmware-emulation-lab

make lint
make validate-example

cp examples/example-target/target.json profiles/my-target.local.json
$EDITOR profiles/my-target.local.json

python3 scripts/fw_scan.py firmware.bin
scripts/fw_extract.sh firmware.bin extracted/

# 从 templates/lab/ 组装二层 lab，然后按顺序验证：
# 1. console/banner
# 2. HTTP/服务可达
# 3. 非破坏 marker
# 4. 反弹 shell
```

## 核心规则

1. **先授权**：只打自有或书面授权设备。
2. **一个目标一个 profile**：不混用 artifact、地址、runtime 资产。
3. **每版本自己的素材**：rootfs、native binary、QEMU、fw 参数、device 文件都从目标自己的固件解。
4. **SHA-256 门槛**：只有 binary hash 相同才复用地址表；不同就重新定位和校准。
5. **不要补丁漏洞路径**：lab 稳定性补丁不能碰 parser、dispatch、输出函数、串口 harness；
   所有补丁必须披露。
6. **guest 证据与 harness 证据分开**：serial/console/断点决定 bug 是否触发；宿主 shell 容器
   不是 bug 的证明。
7. **先 marker 后 shell**：先用非破坏命令验证 sink/return site，再换反弹。
8. **注意 payload 上限**：串口/console 读取器常截断，命令长度要实测。
9. **一次一个 guest**：bridge/tap/端口/共享内存/日志/服务名按目标隔离。
10. **仓库不放厂商二进制**：只发布方法论、合成/已授权元数据和脱敏证据。

## 目录

- `docs/`：架构、固件提取、地址定位、lab 组装、PoC 验证、可移植性、排错、证据/保真度、
  发布与脱敏。
- `scripts/`：固件扫描/提取、qemu-user、串口桥、校验和修正、marker 探测、稳定端口转发、
  profile 校验。
- `templates/`：target profile、JSON schema、二层 lab 启动/网络/补丁/systemd 模板。
- `examples/`：合成示例（地址全 0、hash 全 0），不包含真实目标。
- `SKILL.md`：给 AI agent 的流程、硬规则、停止条件。

## 作为 Agent Skill 使用

```bash
cp -a firmware-emulation-lab ~/.agents/skills/embedded-firmware-lab
```

或直接把仓库路径交给 agent。`SKILL.md` 在根目录，包含触发描述、工作流和文件索引。

## 不做什么

- 不含厂商固件、解密密钥、凭据或真实目标数据。
- 不含具体目标地址或成品 exploit。
- 不保证 PoC 跨 build 可移植。
- 不替代授权、漏洞披露流程或法律审查。

## 许可证

MIT，见 [LICENSE](LICENSE)。
