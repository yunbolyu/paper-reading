"""安全四大会（IEEE S&P · USENIX Security · CCS · NDSS）合集的主题树。

两级：theme（大主题）→ topic（子题）。每篇论文归一个主 topic（top），可带一个次选（alt）。
口径对照 2026 年四个会的录用列表归纳，和 cs.CR 日榜的十个 topic 是两套体系，不要互相硬套。

结构与 se-venues 的 ledger.js 一致：{id, en, zh, blurb, scope, topics:[{id, en, zh, def, kw}]}。
scope 一律 "SEC"（页面用它决定色条颜色）。
"""

THEMES = [
    {"id": "software-systems-security", "en": "Software & Systems Security", "zh": "软件与系统安全",
     "blurb": "把程序、内核、固件当作攻击面：漏洞怎么找（模糊测试、程序分析）、怎么利用与缓解（内存安全、沙箱隔离）、"
              "补丁与供应链怎么管。LLM 做模糊测试或漏洞发现的工作归「AI 赋能安全」，这里放的是以软件本身为对象的方法。",
     "scope": "SEC",
     "topics": [
         {"id": "fuzzing-vuln-discovery", "en": "Fuzzing & Vulnerability Discovery", "zh": "模糊测试与漏洞发现",
          "def": "以发现软件漏洞为目标的测试技术：灰盒 / 定向 / 生成式模糊测试、harness 生成、针对编译器 / 浏览器 / JS 引擎 / "
                 "数据库 / 协议栈 / 内核子系统的 fuzzer、符号执行与 concolic 执行、补丁验证型 fuzzing。LLM 驱动的 fuzzer 归 AI 赋能安全。",
          "kw": ["fuzzing", "directed fuzzing", "concolic execution", "harness generation", "bug finding"]},
         {"id": "program-binary-analysis", "en": "Program & Binary Analysis", "zh": "程序分析与二进制分析",
          "def": "静态 / 动态程序分析用于安全：污点分析、间接调用解析、反汇编与反编译、二进制结构恢复、反混淆、"
                 "编译器来源识别、大规模静态扫描规则；对象是代码本身而非某类漏洞的利用。",
          "kw": ["static analysis", "taint analysis", "decompilation", "disassembly", "deobfuscation", "binary analysis"]},
         {"id": "memory-safety-exploitation", "en": "Memory Safety, Exploitation & Mitigations", "zh": "内存安全、利用与缓解",
          "def": "内存破坏漏洞的利用技术与缓解机制：堆利用、代码重用（ROP / JOP）、CFI、XoM、边界检查、ARM MTE、CHERI 能力系统、"
                 "Rust 的 unsafe 边界、编译器插桩型防护。",
          "kw": ["memory safety", "exploitation", "CFI", "CHERI", "MTE", "Rust unsafe", "mitigation"]},
         {"id": "os-kernel-isolation", "en": "OS, Kernel & Isolation", "zh": "操作系统、内核与隔离",
          "def": "内核与系统软件安全：内核漏洞检测与审计、eBPF 安全策略、特权分离与沙箱、容器 / 虚拟机隔离、系统调用接口攻击面、"
                 "桌面 / 移动操作系统的权限模型（Android 权限、macOS 服务）。",
          "kw": ["kernel", "eBPF", "sandbox", "privilege separation", "container", "OS security"]},
         {"id": "firmware-embedded", "en": "Firmware & Embedded Systems", "zh": "固件与嵌入式系统",
          "def": "IoT 设备、路由器、摄像头、微控制器的固件安全：固件重托管与仿真、固件 fuzzing、认证绕过、内部服务攻击面、"
                 "废弃设备与厂商停更的安全后果。",
          "kw": ["firmware", "IoT", "rehosting", "embedded", "microcontroller"]},
         {"id": "supply-chain-patching", "en": "Software Supply Chain & Patch Management", "zh": "软件供应链与补丁管理",
          "def": "依赖与构建链路的安全：包仓库与容器镜像中的恶意组件、CI/CD 权限、提交签名、可复现构建、安全补丁的质量与传播、"
                 "CVE 的报告与处置实践、安全公告管理。",
          "kw": ["supply chain", "patch", "CVE", "package registry", "CI/CD", "reproducible build"]},
     ]},

    {"id": "hardware-microarchitecture", "en": "Hardware & Microarchitectural Security", "zh": "硬件与微架构安全",
     "blurb": "处理器、内存、加速器与可信硬件层面的攻防：瞬态执行与缓存侧信道、Rowhammer、TEE 与机密计算、GPU、"
              "以及硬件设计阶段的漏洞与木马。",
     "scope": "SEC",
     "topics": [
         {"id": "transient-execution-side-channels", "en": "Transient Execution & Microarchitectural Side Channels", "zh": "瞬态执行与微架构侧信道",
          "def": "Spectre 类瞬态执行攻击、分支预测器与前端预测器的泄漏、缓存 / 一致性 / 频率（Hertzbleed）侧信道、"
                 "面向这类攻击的硬件或编译器缓解、侧信道基准方法论。",
          "kw": ["Spectre", "transient execution", "cache side channel", "branch predictor", "speculation"]},
         {"id": "rowhammer-memory-attacks", "en": "Rowhammer & Memory Attacks", "zh": "Rowhammer 与内存攻击",
          "def": "DRAM 的 Rowhammer 攻击与防御（含 DDR5、GDDR）、内存总线插入 / 别名攻击、针对机密计算的物理内存干扰。",
          "kw": ["Rowhammer", "DRAM", "DDR5", "memory interposer", "bit flip"]},
         {"id": "tee-confidential-computing", "en": "TEE & Confidential Computing", "zh": "可信执行环境与机密计算",
          "def": "SGX / TDX / SEV-SNP / TrustZone 等 TEE 的攻击面（中断计数、侧信道、构建可复现性）、enclave 数据保护、"
                 "机密虚拟机的状态回滚与完整性、基于 TEE 的系统设计。",
          "kw": ["SGX", "TDX", "SEV-SNP", "TEE", "confidential computing", "enclave"]},
         {"id": "gpu-accelerator-security", "en": "GPU & Accelerator Security", "zh": "GPU 与加速器安全",
          "def": "GPU / NPU / TPU 的隔离与侧信道、GPU 驱动与内存隔离漏洞、GPU 上的代码注入、多 GPU 互连泄漏、"
                 "面向 ML 推理硬件的故障与内存错误攻击。",
          "kw": ["GPU", "accelerator", "NVIDIA", "Apple Silicon", "vGPU", "TPU"]},
         {"id": "hardware-design-security", "en": "Hardware Design Security", "zh": "硬件设计安全",
          "def": "RTL / HLS 设计中的漏洞与时序侧信道检测、硬件木马、处理器安全性质的形式化验证、启动链与 bootloader 安全、"
                 "安全推测的模型检验。",
          "kw": ["hardware bug", "RTL", "hardware Trojan", "formal verification", "bootloader"]},
     ]},

    {"id": "network-web-security", "en": "Network, Web & Mobile Security", "zh": "网络、Web 与移动安全",
     "blurb": "互联网基础设施与应用层的安全：DNS / BGP / TCP 等协议的漏洞与测量、Web 应用与浏览器、移动与小程序生态、"
              "无线与蜂窝、认证与身份、DoS 与入侵检测。",
     "scope": "SEC",
     "topics": [
         {"id": "internet-protocols-infrastructure", "en": "Internet Protocols & Infrastructure", "zh": "网络协议与基础设施",
          "def": "DNS（缓存投毒、解析器漏洞、DoH）、BGP / RPKI、TCP / QUIC / SSH / NTP、IPv6 暴露面、IXP、证书透明度等"
                 "互联网基础设施的漏洞发现、形式化分析与大规模测量。",
          "kw": ["DNS", "BGP", "RPKI", "TCP", "QUIC", "IPv6", "NTP"]},
         {"id": "web-application-security", "en": "Web Application Security", "zh": "Web 应用安全",
          "def": "Web 应用的漏洞检测与利用：访问控制缺陷、注入、认证绕过、反向代理与中间件缺陷、黑盒 / 白盒扫描、"
                 "PHP / JS 等 Web 后端的漏洞复现与修复、Web 安全测量的抽样方法。",
          "kw": ["web application", "access control", "XSS", "scanning", "PHP", "REST API"]},
         {"id": "browser-security", "en": "Browser Security", "zh": "浏览器安全",
          "def": "浏览器与扩展的安全：站点隔离、进程隔离、JS 引擎堆沙箱、扩展 fuzzing 与 API 密钥泄漏、广告拦截器、"
                 "agentic 浏览器带来的新边界。",
          "kw": ["browser", "site isolation", "extension", "JavaScript engine", "Chromium"]},
         {"id": "mobile-app-ecosystems", "en": "Mobile & App Ecosystems", "zh": "移动与应用生态",
          "def": "Android / iOS / 小程序 / app-in-app 生态的安全：点击劫持、权限模型、OAuth 误用、SDK 与第三方库、"
                 "TLS 插桩覆盖、Apple 平台特性（Lockdown Mode、Find My、iMessage）的分析。",
          "kw": ["Android", "iOS", "mini-program", "app-in-app", "SDK", "permission"]},
         {"id": "wireless-cellular-iot-networks", "en": "Wireless, Cellular & Satellite", "zh": "无线、蜂窝与卫星通信",
          "def": "Wi-Fi、BLE、5G、卫星、RFID / NFC 等无线链路的攻击与防御：客户端隔离、控制面威胁、调度信息解码、"
                 "智能反射面、干扰与定位、配对协议安全。",
          "kw": ["Wi-Fi", "BLE", "5G", "satellite", "wireless", "jamming"]},
         {"id": "authentication-identity", "en": "Authentication & Identity", "zh": "认证与身份",
          "def": "认证机制与身份系统：passkey / FIDO 的采用与撤销、MFA、密码强度与猜测、OAuth / SSO / 身份代理的漏洞、"
                 "持续认证与生物特征、凭证检查服务、eID 与匿名凭证绑定。",
          "kw": ["passkey", "MFA", "OAuth", "SSO", "password", "authentication"]},
         {"id": "intrusion-detection-dos", "en": "Intrusion Detection, Traffic Analysis & DoS", "zh": "入侵检测、流量分析与 DoS",
          "def": "网络入侵检测系统（含图 / 溯源图方法与概念漂移）、加密流量分类、数据外泄检测、DDoS 与应用层 DoS 的攻击与缓解、"
                 "可编程数据面的攻击诊断。",
          "kw": ["NIDS", "provenance", "traffic classification", "DDoS", "exfiltration", "anomaly detection"]},
     ]},

    {"id": "cryptography", "en": "Cryptography", "zh": "密码学",
     "blurb": "密码学构造、协议与实现：零知识证明、MPC 与同态加密、后量子、门限与分布式密钥、签名与匿名凭证、"
              "协议的形式化分析、实现层的侧信道，以及加密数据上的检索与泄漏。",
     "scope": "SEC",
     "topics": [
         {"id": "zero-knowledge-proofs", "en": "Zero-Knowledge Proofs & SNARKs", "zh": "零知识证明与 SNARK",
          "def": "zk-SNARK / STARK 的构造与加速（sum-check、多项式承诺、VOLE、折叠）、zkVM 与电路的正确性验证与 fuzzing、"
                 "面向 ML 推理 / 数据库 / 凭证 / 图像的零知识应用、ZKP 电路缺陷检测。",
          "kw": ["zk-SNARK", "zero-knowledge", "zkVM", "polynomial commitment", "sum-check", "VOLE"]},
         {"id": "mpc-fhe", "en": "MPC, FHE & Private Computation", "zh": "多方计算与同态加密",
          "def": "安全多方计算（混淆电路、秘密分享、OPRF、PSI、私有集合运算、不经意洗牌）、全同态加密（bootstrapping、"
                 "编译器、硬件加速）、隐私保护推理与训练的密码学协议。",
          "kw": ["MPC", "FHE", "garbled circuit", "PSI", "OPRF", "secret sharing", "CKKS", "TFHE"]},
         {"id": "post-quantum-crypto", "en": "Post-Quantum Cryptography", "zh": "后量子密码",
          "def": "格 / 编码 / 哈希基的后量子构造与分析：签名（Falcon、ML-DSA、VOLE-in-the-Head）、KEM、ABE、"
                 "后量子协议迁移（WireGuard、Signal 的 PQ 棘轮）、PQC 实现的密钥恢复攻击。",
          "kw": ["post-quantum", "lattice", "ML-KEM", "ML-DSA", "Falcon", "PQC migration"]},
         {"id": "threshold-distributed-keys", "en": "Threshold Cryptography & Distributed Keys", "zh": "门限密码与分布式密钥",
          "def": "门限签名 / 门限加密 / 门限 FHE、分布式密钥生成、主动安全秘密分享、密钥备份与恢复、动态委员会。",
          "kw": ["threshold signature", "DKG", "secret sharing", "threshold FHE", "key recovery"]},
         {"id": "signatures-credentials-primitives", "en": "Signatures, Credentials & Primitives", "zh": "签名、匿名凭证与密码原语",
          "def": "签名方案（适配器签名、聚合签名、多重签名、盲签名）、匿名凭证与匿名令牌、哈希函数与对称设计、"
                 "注册加密、时间锁谜题等密码原语的构造与安全证明。",
          "kw": ["signature", "anonymous credential", "anonymous token", "hash function", "adaptor signature"]},
         {"id": "protocol-analysis-formal", "en": "Protocol Analysis & Formal Verification", "zh": "协议分析与形式化验证",
          "def": "用 Tamarin / ProVerif / CryptoVerif / Squirrel / F* 等工具对 Signal、TLS、支付、投票、认证协议做符号或计算模型下的"
                 "形式化分析，协议标准（STIR/SHAKEN、Fast Pair、EMV）的手工或自动化安全分析，验证工具本身的改进。",
          "kw": ["Tamarin", "ProVerif", "formal verification", "protocol analysis", "Signal", "symbolic model"]},
         {"id": "crypto-implementation-security", "en": "Cryptographic Implementation Security", "zh": "密码实现安全",
          "def": "密码实现层的问题：常量时间与侧信道泄漏、故障攻击、硬件钱包与 HSM、实现 bug 导致的密钥恢复、"
                 "密码库的验证编译、密码学工程实践的实证研究。",
          "kw": ["side-channel", "constant-time", "implementation", "key recovery", "hardware wallet"]},
         {"id": "encrypted-data-oblivious-retrieval", "en": "Encrypted Data, ORAM & PIR", "zh": "加密数据检索与泄漏",
          "def": "ORAM、PIR、可搜索加密、加密数据库与 TEE 数据库的设计及其泄漏攻击（推断攻击、快照泄漏）、"
                 "不经意消息检索、私有查询与聚合。",
          "kw": ["ORAM", "PIR", "searchable encryption", "encrypted database", "leakage attack", "OMR"]},
     ]},

    {"id": "blockchain-distributed", "en": "Blockchain & Distributed Systems", "zh": "区块链与分布式系统",
     "blurb": "共识与 BFT 协议、链上应用与 MEV、智能合约与跨链桥、隐私支付与去中心化身份。密码构造本身归密码学，"
              "这里放的是以链或分布式协议为对象的工作。",
     "scope": "SEC",
     "topics": [
         {"id": "consensus-bft", "en": "Consensus & BFT", "zh": "共识与 BFT",
          "def": "拜占庭容错、DAG 共识、异步 / 睡眠共识的可行性与复杂度、审查抵抗、分片、委员会选择、共识的形式化证明与活性攻击。",
          "kw": ["consensus", "BFT", "DAG", "sharding", "liveness", "censorship resistance"]},
         {"id": "defi-smart-contracts-mev", "en": "DeFi, Smart Contracts & MEV", "zh": "DeFi、智能合约与 MEV",
          "def": "智能合约漏洞与审计（含闭源合约、字节码取证）、DAO 治理攻击、MEV 与抢跑、meme 币操纵、跨链桥与 L2、"
                 "链上攻击与欺诈的测量。",
          "kw": ["smart contract", "DeFi", "MEV", "DAO", "bridge", "Ethereum"]},
         {"id": "private-payments-decentralized-identity", "en": "Private Payments & Decentralized Identity", "zh": "隐私支付与去中心化身份",
          "def": "匿名 / 可审计支付、比特币链下交易与批处理、门限加密防 MEV 的 mempool 隐私、抗女巫的去中心化身份、"
                 "区块链上的隐私协议。",
          "kw": ["private payment", "Bitcoin", "decentralized identity", "mempool privacy", "anonymous payment"]},
     ]},

    {"id": "ml-security", "en": "Security of Machine Learning & LLMs", "zh": "机器学习与大模型安全",
     "blurb": "把模型当作攻击对象或防护对象：越狱与提示注入、agent 安全、投毒与后门、对抗样本、模型隐私与遗忘、"
              "生成内容的滥用与水印、隐私保护与可验证推理。用模型去做安全任务的归「AI 赋能安全」。",
     "scope": "SEC",
     "topics": [
         {"id": "jailbreak-prompt-injection-alignment", "en": "Jailbreaks, Prompt Injection & Safety Alignment", "zh": "越狱、提示注入与安全对齐",
          "def": "对 LLM / 多模态模型的越狱攻击与防御、提示注入（含 Web 页面、插件、结构化输出通道）及其定位与归因、"
                 "护栏评估、微调 / 推理训练对安全性的侵蚀、安全对齐迁移、资源耗尽型攻击。",
          "kw": ["jailbreak", "prompt injection", "guardrail", "safety alignment", "LLM", "red teaming"]},
         {"id": "llm-agent-security", "en": "LLM Agent Security", "zh": "LLM Agent 安全",
          "def": "工具调用 / MCP / skills / 计算机使用 / GUI agent / Web agent 的攻击面与防护：工具选择攻击、动作重绑定、"
                 "记忆投毒、权限与能力约束、agent 的可验证执行与治理、agentic 工作流劫持。",
          "kw": ["LLM agent", "MCP", "tool use", "GUI agent", "computer-use", "agent skills"]},
         {"id": "poisoning-backdoors-model-integrity", "en": "Poisoning, Backdoors & Model Integrity", "zh": "投毒、后门与模型完整性",
          "def": "训练数据 / RAG 知识库 / 微调过程的投毒，模型与任务向量中的后门，模型仓库与预训练模型生态的供应链风险，"
                 "DL 编译器与模型加载的完整性，架构后门检测，后门遗忘。",
          "kw": ["poisoning", "backdoor", "RAG poisoning", "model hub", "supply chain", "trojan"]},
         {"id": "adversarial-examples-robustness", "en": "Adversarial Examples & Robustness", "zh": "对抗样本与鲁棒性",
          "def": "数字域对抗样本与可证明鲁棒性（含 GNN、量子分类器、conformal prediction）、多模态与语音 / 说话人识别的对抗攻击、"
                 "深度估计与检索系统的对抗漏洞；物理世界针对自动驾驶 / 机器人感知的攻击归网络物理系统。",
          "kw": ["adversarial example", "certified robustness", "evasion", "speaker verification", "multimodal"]},
         {"id": "model-privacy-extraction-unlearning", "en": "Model Privacy, Extraction & Unlearning", "zh": "模型隐私、提取与遗忘",
          "def": "成员推断、训练数据与系统提示提取、记忆化审计、梯度反演与联邦学习隐私、模型窃取与配置泄漏、"
                 "机器遗忘与概念擦除、数据使用审计与版权归属、模型 IP 保护。",
          "kw": ["membership inference", "extraction", "unlearning", "memorization", "gradient inversion", "watermark"]},
         {"id": "generative-content-deepfakes-watermarking", "en": "Generative Content, Deepfakes & Watermarking", "zh": "生成内容、深伪与水印",
          "def": "深度伪造的检测与主动防御、AI 生成文本 / 图像的检测与水印、文生图模型的不安全内容生成与过滤、"
                 "语音克隆与语音转换的溯源、生成内容的作者证明。",
          "kw": ["deepfake", "watermarking", "text-to-image", "AI-generated content", "voice cloning", "concept erasure"]},
         {"id": "private-verifiable-ml", "en": "Private & Verifiable ML Inference", "zh": "隐私保护与可验证推理",
          "def": "基于 MPC / FHE / TEE 的隐私保护推理与训练（Transformer、CNN、决策树）、分割推理的泄漏、可验证推理（zkML）、"
                 "端侧模型保护与混淆、差分隐私训练的分析。",
          "kw": ["private inference", "PPML", "zkML", "split inference", "TEE inference", "DP-SGD"]},
     ]},

    {"id": "ai-for-security", "en": "AI for Security", "zh": "AI 赋能安全",
     "blurb": "用 LLM 或机器学习去完成安全任务：驱动模糊测试与漏洞发现、自动化渗透与 CVE 复现、学习式的恶意软件 / 流量 / "
              "钓鱼检测、安全运营与逆向分析辅助、以及对这些 AI 安全工具本身的评估。",
     "scope": "SEC",
     "topics": [
         {"id": "llm-vuln-discovery-pentest", "en": "LLM-Driven Vulnerability Discovery & Pentesting", "zh": "LLM 驱动的漏洞发现与渗透",
          "def": "LLM 驱动的 fuzzing 与 harness 生成、漏洞检测与补丁审计、CVE 复现与 PoV 生成、自主渗透与权限提升、"
                 "LLM 辅助的协议与共识验证、规约生成；研究对象是「用模型找漏洞」而非模型自身的漏洞。",
          "kw": ["LLM fuzzing", "agentic pentest", "CVE reproduction", "vulnerability detection", "LLM-assisted verification"]},
         {"id": "ml-detection-malware-phishing", "en": "Learning-Based Detection: Malware, Phishing & Abuse", "zh": "学习式检测：恶意软件、钓鱼与滥用",
          "def": "机器学习驱动的恶意软件分类与漂移适应、钓鱼邮件与诈骗检测、恶意广告与 bot 检测、欺诈检测的图方法；"
                 "针对这些检测器的对抗性规避也归这里。",
          "kw": ["malware detection", "phishing", "concept drift", "fraud detection", "evasion"]},
         {"id": "ai-security-operations-analysis", "en": "AI for Security Operations & Analysis", "zh": "AI 辅助安全运营与分析",
          "def": "LLM 在 SOC、威胁情报归因、审查规避策略发现、逆向工程（函数命名、反编译评估）、法律与政策到安全策略的转化、"
                 "安全教育中的应用与实证评估。",
          "kw": ["SOC", "threat intelligence", "reverse engineering", "LLM for security", "policy"]},
     ]},

    {"id": "privacy", "en": "Privacy", "zh": "隐私",
     "blurb": "差分隐私的机制与分析、追踪与指纹、合规与监管实践、设备与传感器层面的隐私泄漏、匿名通信与审查规避、"
              "端到端加密通信。",
     "scope": "SEC",
     "topics": [
         {"id": "differential-privacy", "en": "Differential Privacy", "zh": "差分隐私",
          "def": "中心 / 本地 / 洗牌模型下的差分隐私机制与估计、DP 下的图与表格数据合成、DP-SGD 的安全性分析、"
                 "对 LDP 协议的投毒、DP 部署的审计与登记。",
          "kw": ["differential privacy", "LDP", "shuffle model", "DP-SGD", "private estimation"]},
         {"id": "web-tracking-fingerprinting", "en": "Web Tracking & Fingerprinting", "zh": "Web 追踪与指纹",
          "def": "浏览器指纹与反指纹、第三方追踪与标签管理器的测量、Privacy Sandbox、网页指纹攻击（含 HTTP/2、Tor 流量关联）、"
                 "URL 扫描服务与短信链接带来的数据泄漏。",
          "kw": ["fingerprinting", "web tracking", "Privacy Sandbox", "website fingerprinting", "ad tech"]},
         {"id": "privacy-compliance-regulation", "en": "Privacy Compliance & Regulation", "zh": "隐私合规与监管",
          "def": "GDPR / CCPA / 年龄验证等法规的合规测量：同意与撤回、数据访问权、数据删除、数据经纪人、隐私政策与代码的一致性、"
                 "SDK 与第三方库开发者的合规实践、监管落地的组织研究。",
          "kw": ["GDPR", "CCPA", "consent", "compliance", "age verification", "data broker"]},
         {"id": "device-sensor-privacy-leaks", "en": "Device & Sensor Privacy Leaks", "zh": "设备与传感器隐私泄漏",
          "def": "从传感器 / 侧信道推断隐私：键盘输入、位置、注视、语音、脑机接口与 VR/AR 信号；系统层面的位置追踪、"
                 "设备标识关联、图像去模糊再识别；以隐私推断为目标，不以密码密钥为目标。",
          "kw": ["side channel", "location privacy", "keystroke inference", "VR/AR", "eavesdropping", "re-identification"]},
         {"id": "anonymity-censorship", "en": "Anonymous Communication & Censorship", "zh": "匿名通信与审查规避",
          "def": "Tor 与匿名路由的攻击与改进、审查测量与规避系统（Snowflake 等）、流量关联、匿名网络的描述符与路由。",
          "kw": ["Tor", "anonymity", "censorship", "circumvention", "flow correlation"]},
         {"id": "secure-messaging-e2ee", "en": "Secure Messaging & E2EE", "zh": "安全消息与端到端加密",
          "def": "端到端加密消息系统（Signal、WhatsApp、iMessage、Olvid、SecureDrop）的协议设计、泄漏分析、滥用举报与第三方审核、"
                 "邮件加密网关、密钥备份与后妥协安全。",
          "kw": ["E2EE", "Signal", "secure messaging", "post-compromise security", "abuse reporting"]},
     ]},

    {"id": "human-factors-society", "en": "Human Factors & Society", "zh": "人因与社会",
     "blurb": "以人为研究对象的安全与隐私研究：可用性、弱势群体、开发者与组织实践、诈骗与网络犯罪、平台滥用与内容安全，"
              "以及安全研究共同体自身的伦理。",
     "scope": "SEC",
     "topics": [
         {"id": "usable-security", "en": "Usable Security & Authentication UX", "zh": "可用安全与认证体验",
          "def": "认证机制（passkey、MFA、客户端证书）的可用性研究、安全警告与建议的理解、用户对安全机制的感知、"
                 "面向普通用户的安全工具评估。",
          "kw": ["usable security", "usability study", "warnings", "user perception", "MFA"]},
         {"id": "at-risk-users-inclusive", "en": "At-Risk Users & Inclusive Security", "zh": "弱势群体与包容性安全",
          "def": "儿童、视障与听障用户、留学生、少数世界国家用户、生殖健康场景等群体的安全与隐私需求，"
                 "访问性缺陷、性威胁与骚扰的应对、社区化的集体安全实践。",
          "kw": ["at-risk users", "accessibility", "children", "inclusive", "marginalized"]},
         {"id": "developers-organizations-practice", "en": "Developers, Organizations & Security Practice", "zh": "开发者、组织与安全实践",
          "def": "开发者与维护者的安全行为（CVE 处理、密码学实践、AI 辅助编码的安全）、组织安全意识与零信任落地、"
                 "威胁建模实践、供应链安全评估、安全研究的伦理与社区规范、安全教育。",
          "kw": ["developer study", "organization", "security awareness", "threat modeling", "ethics", "education"]},
         {"id": "scams-fraud-cybercrime", "en": "Scams, Fraud & Cybercrime", "zh": "诈骗、欺诈与网络犯罪",
          "def": "电话 / 短信 / 语音克隆诈骗、勒索软件谈判、技术支持骗局与反诈骗者、地下市场与黑话、游戏作弊与反作弊，"
                 "以人与经济链条为对象的测量与干预。",
          "kw": ["scam", "fraud", "ransomware", "cybercrime", "underground", "cheating"]},
         {"id": "online-abuse-content-safety", "en": "Online Abuse & Content Safety", "zh": "平台滥用与内容安全",
          "def": "仇恨言论、非自愿亲密图像、社群毒性、游戏与社交 XR 平台的危害、事实核查与内容审核机制的安全。",
          "kw": ["hate speech", "NCII", "toxicity", "content moderation", "online harm"]},
     ]},

    {"id": "cyber-physical-systems", "en": "Cyber-Physical & Physical-Layer Security", "zh": "网络物理系统与物理层安全",
     "blurb": "自动驾驶与机器人、传感器与执行器、工业控制与电网、车载系统：攻击从物理信号进入、后果落在物理世界。",
     "scope": "SEC",
     "topics": [
         {"id": "autonomous-driving-robotics", "en": "Autonomous Driving & Robotics Security", "zh": "自动驾驶与机器人安全",
          "def": "自动驾驶感知 / 规划 / 协同感知的物理世界攻击（点云欺骗、延迟攻击、场景注入）、机器人触觉与视觉跟踪系统的劫持、"
                 "驾驶员对攻击的态势感知。",
          "kw": ["autonomous driving", "robotics", "perception attack", "LiDAR", "collaborative perception"]},
         {"id": "sensor-signal-attacks", "en": "Sensor & Physical-Signal Attacks", "zh": "传感器与物理信号攻击",
          "def": "声学 / 电磁 / 激光 / 射频等物理信号对传感器、麦克风、摄像头、键盘与打印机的攻击与防护，"
                 "以密码密钥或系统控制为目标的物理侧信道；以推断个人隐私为目标的归隐私主题。",
          "kw": ["acoustic attack", "electromagnetic", "laser", "sensor spoofing", "physical side channel"]},
         {"id": "ics-critical-infrastructure", "en": "ICS, Grid & Critical Infrastructure", "zh": "工业控制与关键基础设施",
          "def": "工业控制系统与 PLC 的测试与攻击、电网与分布式能源的脆弱性、救援 CPS 的安全授权、工业流量的过程变量恢复。",
          "kw": ["ICS", "PLC", "power grid", "critical infrastructure", "SCADA"]},
         {"id": "automotive-vehicle-systems", "en": "Automotive & In-Vehicle Systems", "zh": "汽车与车载系统",
          "def": "智能网联汽车的访问控制与权限撤销、车载信息娱乐系统的跨域攻击、车辆协议与 OTA 的安全分析。",
          "kw": ["connected vehicle", "in-vehicle", "automotive", "IVI", "V2X"]},
     ]},

    {"id": "malware-attack-campaigns", "en": "Malware & Attack Campaigns", "zh": "恶意软件与攻击活动",
     "blurb": "以攻击者的工具与活动为对象：恶意软件的分析、脱壳与混淆，钓鱼、恶意广告、僵尸网络等活动的技术测量。"
              "以学习模型做检测的归 AI 赋能安全，以受害者 / 经济链条为对象的归人因与社会。",
     "scope": "SEC",
     "topics": [
         {"id": "malware-analysis-obfuscation", "en": "Malware Analysis & Obfuscation", "zh": "恶意软件分析与混淆",
          "def": "恶意软件的动态分析与强制执行、商用虚拟化壳与脚本混淆的去除、规避检测的命令重写、"
                 "嵌入在 LLM 参数中的恶意载荷等新型载体。",
          "kw": ["malware", "obfuscation", "unpacking", "forced execution", "evasion"]},
         {"id": "attack-campaign-measurement", "en": "Attack Campaign Measurement", "zh": "攻击活动测量",
          "def": "对真实攻击活动的大规模测量与溯源：JS 注入活动、恶意 bot 与容器仓库滥用、僵尸网络自夸、主机名投毒、"
                 "API 密钥暴露、IoT 废弃设备被利用、漏洞通知的响应。",
          "kw": ["measurement", "campaign", "botnet", "in the wild", "attribution"]},
     ]},
]

TAGS = [
    {"id": "sok", "en": "SoK / Survey", "zh": "SoK / 系统化"},
    {"id": "measurement", "en": "Measurement Study", "zh": "测量研究"},
    {"id": "human-study", "en": "Human-Subject Study", "zh": "人类被试研究"},
    {"id": "benchmark-dataset", "en": "Benchmark / Dataset", "zh": "基准与数据集"},
    {"id": "formal-verification", "en": "Formal Methods", "zh": "形式化方法"},
    {"id": "llm-based", "en": "LLM-Based", "zh": "基于大模型"},
    {"id": "attack", "en": "New Attack", "zh": "新攻击"},
    {"id": "defense", "en": "New Defense / System", "zh": "新防御 / 系统"},
    {"id": "industrial-or-large-scale", "en": "Industrial / Large-Scale", "zh": "工业实践与大规模"},
]

TOPIC_IDS = [t["id"] for th in THEMES for t in th["topics"]]
TAG_IDS = [t["id"] for t in TAGS]
