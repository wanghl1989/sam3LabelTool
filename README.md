# SAM3 Video Labeling Tool

一个基于 SAM3 的视频对象标注工具，采用前后端分离架构设计。

## 项目结构

```
├── app.log
├── backend
│   ├── API.md
│   ├── app
│   ├── log
│   ├── pyproject.toml
│   ├── requirements.txt
│   ├── sam3_for_sam2_video_task_example.ipynb
│   ├── sam3_video_predictor_example.ipynb
│   ├── tests
│   └── weights
├── CLAUDE.md
├── frontend
│   ├── components.json
│   ├── dist
│   ├── env.d.ts
│   ├── index.html
│   ├── node_modules
│   ├── package.json
│   ├── playwright.config.ts
│   ├── pnpm-lock.yaml
│   ├── src
│   ├── tests
│   ├── tsconfig.json
│   ├── vite.config.ts
│   └── vitest.config.ts
├── pyproject.toml
├── README.md
└── uv.lock

```

## 快速开始

### 后端设置

```bash
# 进入后端目录
cd backend

# 安装依赖
pip install -r requirements.txt

# 确保 SAM3 模型权重位于 backend/weights/sam3.pt
# 如果没有，会自动从 Hugging Face 下载

# 运行开发服务器
python main.py
```

后端服务将在 <http://localhost:8000> 启动

### 前端设置

```bash
# 进入前端目录
cd frontend

# 安装依赖
npm install

# 运行开发服务器
npm run dev
```

前端应用将在 <http://localhost:5173> 启动

## 功能特性

### 后端 (FastAPI)

- **视频加载**: 支持多种视频格式（MP4, AVI, MOV, MKV）
- **SAM3 集成**: 完整的 SAM3 视频对象分割 API
- **两种标注模式**:
  - **视频标注模式**: 使用文本提示查找和标注对象
  - **跟踪标注模式**: 使用点/框提示跟踪特定对象
- **会话管理**: 支持多会话并发，TTL 自动清理
- **流式推理**: SSE 流式传输推理结果
- **多格式导出**: JSON, COCO, YouTube-VIS 格式

### 前端 (Vue3)

- **视频播放器**: 帧级精确导航
- **交互式提示**: 点击添加点提示，拖拽添加框提示
- **实时标注显示**: 覆盖层显示分割掩码和边界框
- **对象管理**: 查看和管理所有标注对象
- **进度跟踪**: 实时显示推理进度

## API 端点

### 视频管理

- `POST /api/video/load` - 加载视频并创建会话
- `GET /api/video/info/{session_id}` - 获取视频信息
- `GET /api/video/frame/{session_id}/{frame_idx}` - 获取视频帧

### 推理控制

- `POST /api/inference/prompt/text` - 添加文本提示
- `POST /api/inference/prompt/point` - 添加点提示
- `POST /api/inference/prompt/box` - 添加框提示
- `POST /api/inference/propagate` - 传播推理（SSE 流式）
- `GET /api/inference/results/{frame_idx}` - 获取推理结果
- `POST /api/inference/clear` - 清空会话提示
- `POST /api/inference/close` - 关闭会话

### 标注管理

- `GET /api/annotations/{session_id}` - 获取标注
- `PUT /api/annotations/{session_id}` - 更新标注
- `DELETE /api/annotations/{session_id}` - 删除标注
- `GET /api/annotations/export/{session_id}` - 导出标注

## 开发

### 运行测试

```bash
# 后端测试
cd backend
pytest tests/ -v

# 前端单元测试
cd frontend
npm run test:unit

# 前端 E2E 测试
cd frontend
npm run test:e2e
```

### 代码风格

项目使用以下工具：

- **后端**: pylint, black
- **前端**: ESLint, Prettier

## 技术栈

### 后端

- FastAPI - Web 框架
- PyTorch - 深度学习框架
- SAM3 - Meta 的视频对象分割模型
- OpenCV - 视频处理
- Pydantic - 数据验证

### 前端

- Vue 3 - 前端框架
- Pinia - 状态管理
- TailwindCSS 4 - 样式框架
- Vite - 构建工具
- Axios - HTTP 客户端
- Playwright - E2E 测试

## 许可证

本项目使用 SAM3 模型，请参考 SAM3 的许可证条款。

## 致谢

- [SAM3](https://github.com/facebookresearch/segment-anything-3) - Meta 的视频对象分割模型
