# 基础镜像：选择NVIDIA官方的CUDA镜像（适配PyTorch的推荐版本）
# 版本说明：
# - CUDA 12.1 + Ubuntu 22.04 是PyTorch 2.0+的主流兼容版本
FROM nvidia/cuda:12.1.0-devel-ubuntu22.04

# 设置环境变量，避免交互提示，指定Python编码
ENV DEBIAN_FRONTEND=noninteractive \
  PYTHONIOENCODING=utf-8 \
  # 强制PyTorch使用GPU
  CUDA_VISIBLE_DEVICES=all

# 设置工作目录
WORKDIR /app

# 安装系统依赖（更新源+基础工具+Python）
RUN apt-get update && apt-get install -y --no-install-recommends \
  curl \
  git \
  python3.10 \
  python3.10-dev \
  python3.10-distutils \
  && rm -rf /var/lib/apt/lists/*

# 建立python3 -> python的软链接
RUN ln -s /usr/bin/python3.10 /usr/bin/python && \
  ln -s /usr/bin/pip3 /usr/bin/pip

# 安装uv包管理器（官方推荐方式）
RUN curl -LsSf https://astral.sh/uv/install.sh | sh

# 将uv加入系统PATH（确保全局可用）
ENV PATH="/root/.cargo/bin:$PATH"

COPY pyproject.toml uv.lock ./
RUN uv sync --system --no-dev  && \
  uv pip install torch torchvision  --index-url https://download.pytorch.org/whl/cu121


# 复制项目全部代码
COPY . .

# 暴露端口（如果你的app需要，比如FastAPI/Flask）
EXPOSE 8000

# 启动命令：运行app/main.py
CMD ["uv", "run", "app/main.py"]
