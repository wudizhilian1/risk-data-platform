# Apache Doris 环境搭建记录（手动部署）

## 1. 环境信息
- Doris 版本：2.0.3
- 部署方式：二进制包手动部署
- 安装路径：/software/doris
- FE 节点：172.24.241.66:9030
- BE 节点：172.24.241.66:9050
- Web UI：http://172.24.241.66:8030

## 2. 部署步骤
1. 下载二进制包并解压到 /software/doris
2. 配置 FE：修改 fe/conf/fe.conf，设置 meta_dir 和 priority_networks
3. 启动 FE：`./bin/start_fe.sh --daemon`
4. 配置 BE：修改 be/conf/be.conf，设置 storage_root_path 和 priority_networks
5. 启动 BE：`./bin/start_be.sh --daemon`
6. 通过 MySQL 客户端执行 `ALTER SYSTEM ADD BACKEND` 注册 BE 节点

## 3. 验证结果
- ✅ FE Web UI 可访问，状态正常
- ✅ BE Alive 状态为 true
- ✅ 数据库 risk_db 创建成功
- ✅ 两张业务表创建成功

## 4. 常用命令
- 启动 FE：`/software/doris/fe/bin/start_fe.sh --daemon`
- 停止 FE：`/software/doris/fe/bin/stop_fe.sh`
- 启动 BE：`/software/doris/be/bin/start_be.sh --daemon`
- 停止 BE：`/software/doris/be/bin/stop_be.sh`