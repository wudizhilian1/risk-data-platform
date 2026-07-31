### 项目日报：Day 35 (2026-08-07)

**项目名称**：大数据风控数据平台 (Risk Data Platform)  
**阶段**：V4.0 深化 —— Doris 实战部署  
**核心任务**：Apache Doris 手动部署与基础验证  
**负责人**：刘震宇

---

#### 一、今日目标
- [x] 下载 Apache Doris 2.0.3 二进制包并手动部署
- [x] 配置并启动 FE（Frontend）和 BE（Backend）
- [x] 解决 Docker 镜像拉取失败问题，改为原生手动部署
- [x] 确认 priority_networks 网络配置（私网 IP 172.24.241.66/24）
- [x] 注册 BE 节点，验证集群状态正常
- [x] 创建数据库 `risk_db` 和两张业务表
- [x] 编写 `docs/doris-setup.md` 并提交 Git

---

#### 二、已完成任务详情

**1. 部署方式调整**

原计划使用 Docker Compose 部署，但因云服务器无法拉取 Docker Hub 海外镜像，改为更稳妥的二进制包手动部署。相比 Docker 方式，手动部署的优势是配置更透明，后续调优更方便，且不依赖外部镜像仓库。

**2. Doris 环境搭建**

| 组件 | 版本 | 部署路径 | 端口 |
|------|------|----------|------|
| FE（Frontend） | 2.0.3 | `/software/doris/fe` | 8030（Web UI）、9030（MySQL 协议）、9010（内部通信） |
| BE（Backend） | 2.0.3 | `/software/doris/be` | 8040（Web UI）、9050（心跳） |

**3. 关键配置决策**

- `priority_networks = 172.24.241.66/24`：配置为云服务器私网 IP。Doris 集群内部通信（FE 与 BE 之间）走内网，延迟更低、带宽更大，且不占用公网流量。客户端通过公网访问 MySQL 协议 9030 端口即可，两者互不冲突。
- `meta_dir = /data/doris/fe/doris-meta`：FE 元数据目录，首次启动会自动初始化。
- `storage_root_path = /data/doris/be/storage`：BE 数据存储目录。

**4. 集群验证**

- FE Web UI（http://47.108.21.181:8030）：可正常访问，Node Status 显示 OK
- BE 注册成功：`ALTER SYSTEM ADD BACKEND "172.24.241.66:9050"` 执行成功
- `SHOW BACKENDS` 显示 Alive=true，SystemDecommissioned=false

**5. 业务表创建**

| 表名 | 对应 Hive 表 | 数据模型 | 分桶键 | 状态 |
|------|-------------|----------|--------|:--:|
| `risk_db.ads_risk_daily` | `ads_risk_daily` | DUPLICATE | `dt` | ✅ |
| `risk_db.ads_channel_compare` | `ads_channel_compare` | DUPLICATE | `channel` | ✅ |

---

#### 三、遇到的问题与解决方案

| 问题 | 原因 | 解决方案 |
|------|------|----------|
| Docker 镜像拉取失败 | 云服务器无法访问 Docker Hub 海外镜像 | 改用二进制包手动部署，完全绕过 Docker |
| `priority_networks` 应填什么 IP | 不清楚应填公网还是私网 IP | 确认为私网 IP（172.24.241.66/24），集群内部通信走内网 |

---

#### 四、今日产出

| 文件 | 路径 |
|------|------|
| Doris 部署文档 | `docs/doris-setup.md` |
| Doris 安装目录 | `/software/doris/`（FE + BE 配置已就绪） |

---

#### 五、明日计划 (Day 36)
- **核心任务**：Doris 数据导入——将 Hive ADS 层数据导入 Doris
- **详细行动**：
  1. 从 Hive 导出 `ads_risk_daily` 和 `ads_channel_compare` 表数据为 CSV
  2. 使用 Stream Load 将 CSV 数据导入 Doris
  3. 验证数据完整性和行数一致性
  4. 提交数据导入脚本和验证结果

---

#### 六、验收标准检查
- [x] Doris 二进制包下载并解压成功
- [x] FE 启动成功，Web UI 可访问
- [x] BE 启动成功，`SHOW BACKENDS` 显示 Alive=true
- [x] 网络配置确认（私网 IP 用于内部通信）
- [x] `risk_db` 数据库和两张业务表创建成功
- [x] `docs/doris-setup.md` 已编写
- [x] 代码已推送 Git

---
