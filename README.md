# QwenPaw-Plugins

[QwenPaw](https://github.com/shanghai-Jerry/QwenPaw) 第三方插件集合，提供可复用的工具型插件。

## 插件列表

| 插件 | 类型 | 版本 | 说明 |
|------|------|------|------|
| [mysql-database](plugins/tool/mysql-database) | tool | 1.2.3 | 可 UI 配置的 MySQL 数据库查询插件，内置连接池 |

## MySQL Database Tool

基于 PyMySQL + DBUtils 连接池的只读数据库查询工具，通过 QwenPaw UI 配置连接参数，无需手动编写配置文件。

### 功能特性

- **只读安全** — 仅允许 `SELECT`、`WITH`、`SHOW`、`DESCRIBE`、`EXPLAIN` 语句，自动拦截 DDL/DML 操作
- **UI 可视化配置** — 连接地址、端口、用户名、密码、数据库等参数均可在 QwenPaw 后台界面填写
- **内置连接池** — 基于 `dbutils.PooledDB`，支持配置最大连接数、最小空闲连接、超时、回收时间等
- **多连接支持** — 最多配置 4 个数据库连接，通过 `connection_name` 参数切换
- **连接测试** — 提供 `test_mysql_connection` 工具，一键验证连接可用性

### 提供的工具

| 工具名 | 说明 |
|--------|------|
| `execute_sql` | 执行只读 SQL 查询，返回列名和逐行结果 |
| `test_mysql_connection` | 测试指定连接是否可达 |

### 安装

**方式一：CLI 命令安装（推荐）**

```bash
# 从本地目录安装
qwenpaw plugin install plugins/tool/mysql-database

# 从 Git 仓库安装
git clone https://github.com/shanghai-Jerry/QwenPaw-Plugins.git
qwenpaw plugin install QwenPaw-Plugins/plugins/tool/mysql-database

# 强制重新安装
qwenpaw plugin install plugins/tool/mysql-database --force
```

> **注意**：插件安装需要 QwenPaw 离线时执行，依赖（`pymysql`、`dbutils`）会由安装程序自动安装。

**方式二：手动安装**

```bash
# 拷贝插件目录
cp -r plugins/tool/mysql-database ~/.qwenpaw/plugins/

# 手动安装依赖
pip install pymysql>=1.0.2 dbutils>=3.0.0
```

### 配置

在 QwenPaw 管理后台的工具设置页面中填写以下参数：

| 参数 | 必填 | 默认值 | 说明 |
|------|------|--------|------|
| 连接名称 | 是 | `default` | 用于 `connection_name` 选择 |
| 主机地址 | 是 | `127.0.0.1` | MySQL 服务器地址 |
| 端口 | 是 | `3306` | MySQL 服务端口 |
| 用户名 | 是 | — | 数据库用户名 |
| 密码 | 是 | — | 数据库密码 |
| 数据库名 | 是 | — | 目标数据库 |
| 字符集 | 否 | `utf8mb4` | 连接字符集 |
| 用途描述 | 否 | — | 帮助 Agent 理解该连接的业务场景 |

连接池参数：

| 参数 | 默认值 | 范围 |
|------|--------|------|
| 最大连接数 | 10 | 1–100 |
| 最小空闲连接数 | 2 | 0–50 |
| 超时时间(秒) | 30 | 1–300 |
| 连接回收时间(秒) | 1800 | 60–86400 |

### 目录结构

```
plugins/
└── tool/
    └── mysql-database/
        ├── plugin.json            # 插件元信息与工具定义
        ├── mysql_database.py      # 插件入口，注册工具
        ├── mysql_database_tool.py # 工具实现（连接池、SQL 执行、安全检查）
        └── requirements.txt       # Python 依赖
```

## 许可证

[Apache License 2.0](LICENSE)
