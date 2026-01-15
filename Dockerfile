FROM python:3.10-slim

WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 升级pip到最新版本
RUN pip install --upgrade pip

# 先安装基础科学计算包（让pip自动选择合适的wheel）
RUN pip install --no-cache-dir numpy pandas

# 复制requirements文件
COPY requirements.txt .

# 安装其他Python依赖（强制重新解析依赖）
RUN pip install --no-cache-dir --force-reinstall -r requirements.txt

# 复制应用代码
COPY app/ ./app/
COPY *.py ./

# 创建必要目录
RUN mkdir -p /app/chroma_db /app/logs

# 暴露端口
EXPOSE 8000

# 启动命令
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]