# 电影行业数据库项目

本项目基于课程 PDF 中“电影行业数据库”的要求完成，现已补齐完整交付物，包括数据库设计、分析报告、MySQL 脚本、Python 演示程序、使用说明书以及示意图和 ER 图等图片资源。

## 项目内容
- 满足第三范式（3NF）的电影行业数据库模型
- MySQL 建库、初始化数据、典型查询脚本
- Python 命令行演示程序
- Flask Web 交互界面
- 外部电影数据采集与导入模块（支持豆瓣爬虫）
- 数据库设计文档、分析报告、代码说明、使用说明书
- ER 图、系统架构图、功能模块图的 `SVG/PNG` 文件

## 目录结构
```text
数据库/
├─ app/                           # Python 演示程序
├─ docs/                          # 设计文档与代码说明
├─ images/                        # 图形输出（SVG / PNG）
├─ reports/                       # 分析报告与使用说明书
├─ sql/                           # SQL 脚本
├─ tools/                         # 辅助脚本
├─ config.example.ps1             # PowerShell 环境变量示例
├─ requirements.txt               # Python 依赖
├─ README.md                      # 项目总说明
└─ run.py                         # 程序入口
```

## 主要文件说明
- `docs/database_tables_visual.html`
  - 在浏览器中打开的物理表结构一览（HTML 表格 + 可选 Mermaid 关系图），与 `sql/01_schema.sql` 一致。
- `docs/电影行业数据库设计.md`
  - 数据库设计文档，包含需求分析、业务规则、ER 模型、3NF 说明、功能设计和模块划分。
- `docs/项目代码说明.md`
  - 代码结构与实现逻辑说明。
- `reports/电影行业数据库分析报告.md`
  - 项目背景、可行性、需求、设计与实现分析。
- `reports/电影行业数据库使用说明书.md`
  - 环境准备、配置方式、运行流程、常见问题。
- `reports/电影数据采集方案.md`
  - API / 爬虫采集思路、映射策略与后续扩展建议。
- `sql/01_schema.sql`
  - 建库建表脚本，包含主键、外键、约束和索引。
- `sql/02_seed.sql`
  - 演示数据脚本。
- `sql/03_queries.sql`
  - 典型查询及演示性增删改 SQL，写操作放在事务中并最终回滚。
- `tools/generate_diagrams.py`
  - 自动生成 ER 图、系统架构图、模块图。
- `app/web.py`
  - Flask Web 应用入口，提供仪表盘、电影管理、基础数据维护和外部数据采集页面。
- `app/ingestion.py`
  - 豆瓣爬虫与外部 API 搜索、详情拉取和规范化处理。

## 环境要求
- Python 3.11
- MySQL 5.7 或更高版本

## MySQL 兼容性说明
- 建库脚本已改为使用 `utf8mb4_general_ci`，避免旧版 MySQL 不支持 `utf8mb4_0900_ai_ci` 的问题。
- 若你使用的是 MySQL 5.7，表中的 `CHECK` 约束通常不会被真正执行，因此输入范围校验主要依赖程序逻辑和使用规范。

## 关键关系说明（避免需求理解偏差）
- `roles` 表同时包含 `movie_id`（电影外键）与 `actor_id`（演员外键），用于表达“演员在某电影中饰演某角色”。
- `narrations` 表同时包含 `movie_id`（电影外键）与 `actor_id`（演员外键），用于表达“某演员在某电影中的旁白内容”。
- 上述设计保持 3NF，不在 `movies` 或 `actors` 主表中冗余存储多值参演/旁白信息。

## 安装依赖
```powershell
python -m pip install -r requirements.txt
```

## 配置数据库连接
可参考 `config.example.ps1` 设置环境变量：

```powershell
$env:MOVIE_DB_HOST="127.0.0.1"
$env:MOVIE_DB_PORT="3306"
$env:MOVIE_DB_USER="root"
$env:MOVIE_DB_PASSWORD="你的密码"
$env:MOVIE_DB_NAME="movie_industry_db"
$env:OMDB_API_KEY=""
$env:TMDB_API_KEY=""
$env:TMDB_BEARER_TOKEN=""
```

## 生成图片
```powershell
python tools/generate_diagrams.py
```

生成结果位于 `images/`：
- `er_diagram.svg` / `er_diagram.png`
- `system_architecture.svg` / `system_architecture.png`
- `function_modules.svg` / `function_modules.png`

## 初始化数据库
### 方式一：通过程序初始化
```powershell
python run.py
```

启动后选择 `1. 初始化数据库`。

### 方式二：手动执行 SQL
```sql
source sql/01_schema.sql;
source sql/02_seed.sql;
```

## 运行演示程序
```powershell
python run.py
```

主要菜单功能包括：
- 数据库初始化
- 电影、演员、导演、公司、类别管理
- 电影与类别、导演、角色、旁白关系维护
- 电影详情、演员参演、导演影片、公司影片、类别影片查询

## 运行 Web 界面
```powershell
python run_web.py
```

启动后在浏览器打开：

```text
http://127.0.0.1:5000
```

**登录报错「表 `accounts` 不存在」时**：当前 MySQL 库仍是旧结构。可选：

- **愿意清空并重装**：用管理员身份进入后点 **「初始化数据库」**（或重新执行 `sql/01_schema.sql` + `sql/02_seed.sql`）。
- **要保留现有电影等数据**：在 MySQL 中执行 `sql/03_auth_tables_migration.sql`（仅新增认证与评论相关表并写入默认管理员）。

默认管理员：**用户名 `admin`**，**密码 `admin123`**。

Web 端主要包含：
- **未登录首页**：仅显示登录与注册入口，不能直接访问业务页面；登录后可按角色进入管理或用户门户。
- **管理员门户**（默认账号 `admin` / `admin123`，初始化数据库后生效；请在生产环境修改密码）：仪表盘、数据库初始化、电影与元数据维护、数据采集导入等全部写操作。
- **普通用户门户**：注册登录后可浏览全部查询页，并在**电影详情**页对电影进行 **0～5 分**评分（均分与星级展示）与**一条**评论；评论列表每页 20 条。
- 查询页面：演员参演、角色、旁白、公司出品等

## 外部数据采集
- 当前优先支持 `豆瓣网站爬虫`
- 同时保留 `OMDb API` 和 `TMDb API` 作为补充来源
- 豆瓣爬虫无需 API Key
- 当前豆瓣爬虫最稳定支持标题、海报、简介和搜索结果抓取；更丰富的人物/角色字段建议配合 TMDb 使用
- 相关 API 环境变量可在 `config.example.ps1` 中配置
- 搜索与导入逻辑见 `app/ingestion.py`
- 方案说明见 `reports/电影数据采集方案.md`

## 项目亮点
- 以 `movies` 为中心构建完整业务模型，结构清晰。
- 通过中间表处理多对多关系，满足规范化要求。
- SQL、程序、文档、图形资源相互对应，便于答辩展示。
- 图片可由脚本重新生成，方便后续修改。

## 后续可扩展方向
- 开发 Web 版本界面，替换命令行演示程序。
- 增加评分、评论、票房、上映地区等扩展功能。
- 增加用户权限、视图、存储过程和统计报表。
