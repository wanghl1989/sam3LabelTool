<div align="center">

**基于SAM3的跟踪自动化标注工具**

采用前后端分离架构设计，支持图片和视频，支持docker部署

</div>

## 项目结构

- backend: fastapi构建的后端
- frontend： vue3+tailwindcss4 构建的前端
- README.md

## 快速开始

### 后端设置

```bash
# 进入后端目录
cd backend

# 安装依赖
uv sync
```

# 运行开发服务器

**确保 SAM3 模型权重位于 backend/weights/sam3.pt**

```
uv run app/main.py
```

后端服务将在 <http://localhost:8000> 启动

### 前端设置

```bash
# 进入前端目录
cd frontend

# 安装依赖
pnpm i

```

# 运行开发服务器

```
pnpm run dev
```

前端应用将在 <http://localhost:5173> 启动

## 功能特性

### 后端 (FastAPI)

- **视频加载**: 支持多种视频格式（MP4, AVI, MOV, MKV）
- **SAM3 集成**: 完整的 SAM3 视频对象分割 API
- **两种标注模式**:
  - **视频标注模式**: 使用文本提示查找和标注对象
  - **跟踪标注模式**: sam2的跟踪模式，使用点/框提示跟踪特定对象
- **会话管理**: 支持多会话并发，TTL 自动清理
- **流式推理**: SSE 流式传输推理结果

### 前端 (Vue3)

- **视频播放器**: 帧级精确导航，支持自动分帧
- **交互式提示**: 点击添加点提示，拖拽添加框提示
- **实时标注显示**: 覆盖层显示分割掩码和边界框
- **对象管理**: 查看和管理所有标注对象
- **进度跟踪**: 实时显示推理进度
- **标注导入导出**： 导入导出标注信息

### docker部署

_TODO_

## 许可证

本项目使用 SAM3 模型，请参考 SAM3 的许可证条款。

## 致谢

- [SAM3](https://github.com/facebookresearch/segment-anything-3) - Meta 的视频对象分割模型

```

```
