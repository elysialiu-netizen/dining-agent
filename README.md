# Agent Playground

当前仓库包含三个本地 Demo / Agent 原型：

- `photo_beginner_agent`: 给摄影小白用户用的出片助手
- `dining_agent`: 给多人聚餐场景用的“今天吃什么”决策 Agent
- `gem_filter_lab`: 自动抠出照片主体并切换宝石滤镜的本地网页 Demo

## 功能

### 出片助手 `photo_beginner_agent`
- 根据场景、平台、风格偏好生成拍摄计划
- 根据现场问题勾选给出即时动作建议
- 生成封面、排版和修图建议
- 生成标题、正文、标签和发布时间建议
- 提供一个本地网页 Demo 和可复用的 Python 引擎

### 吃什么 Agent `dining_agent`
- 输入多人位置、预算、口味和忌口
- 自动推荐去哪家店、吃什么、是否需要排队
- 为每个人输出交通方案、耗时和费用估算
- 提供一个本地网页 Demo 和可复用的 Python 引擎

### 宝石滤镜站 `gem_filter_lab`
- 上传照片后自动提取前景主体
- 一键切换水晶、钻石、翡翠三种宝石滤镜
- 实时调节宝石强度、闪点密度、边缘辉光和背景压暗
- 支持本地预览和导出 PNG

## 目录

- `gem_filter_lab/server.py`: 宝石滤镜站点的本地 HTTP 服务
- `gem_filter_lab/static/`: 自动主体分割 + 宝石滤镜页面
- `photo_beginner_agent/engine.py`: 核心工作流逻辑
- `photo_beginner_agent/server.py`: 本地 HTTP 服务
- `photo_beginner_agent/static/`: Demo 页面
- `tests/test_beginner_photo_agent.py`: 基础单元测试
- `dining_agent/engine.py`: 多人聚餐排序与路线规划逻辑
- `dining_agent/server.py`: 本地 HTTP 服务
- `dining_agent/static/`: Demo 页面
- `tests/test_dining_agent.py`: 基础单元测试

## 启动

出片助手：

```bash
python3 -m photo_beginner_agent.server --host 127.0.0.1 --port 8000
```

然后打开 [http://127.0.0.1:8000](http://127.0.0.1:8000)。

吃什么 Agent：

```bash
python3 -m dining_agent.server --host 127.0.0.1 --port 8010
```

然后打开 [http://127.0.0.1:8010](http://127.0.0.1:8010)。

如果要启用“高德地图实时定位 + 高德餐厅搜索 + 高德路线规划”的网页版模式，可以在项目根目录放一个 `.env`：

```bash
AMAP_WEB_KEY=你的高德 Web 服务 key
```

然后直接启动：

```bash
python3 -m dining_agent.server --host 127.0.0.1 --port 8010
```

如果你更习惯临时环境变量，也可以这样设置：

```bash
export AMAP_WEB_KEY="你的高德 Web 服务 key"
python3 -m dining_agent.server --host 127.0.0.1 --port 8010
```

未配置 `AMAP_WEB_KEY` 时，网页会自动回退到本地演示数据。

网页版结果区会直接显示 3 个状态：

- `高德地图：正常 / 失败 / 超限 / 未配置`
- `高德餐厅：正常 / 失败 / 超限 / 未配置`
- `当前结果：真实数据 / 演示数据`

宝石滤镜站：

```bash
python3 -m gem_filter_lab.server --host 127.0.0.1 --port 8020
```

然后打开 [http://127.0.0.1:8020](http://127.0.0.1:8020)。

## 运行测试

```bash
python3 -m unittest discover -s tests
```

## 手动验证清单

- 切换不同场景后，策划结果里的 `must_shots` 和 `cover_goal` 会变化
- 勾选现场问题后，现场指导里会给出对应动作建议
- 勾选九宫格后，排版建议会输出 9 张图结构
- 切换平台后，文案风格和发布时间建议会变化
- 点击“一键生成全流程”时，四个模块结果都会返回
- 吃什么 Agent 输入多人位置和口味后，会返回推荐店、备选店和每个人路线
- 忌口里填“不吃牛肉”时，不会推荐以和牛为核心的店
- 切换到晚高峰时间时，排队估算会明显上升
