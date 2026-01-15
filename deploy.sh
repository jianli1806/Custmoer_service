#!/bin/bash

echo "🧪 测试部署智能客服系统..."

# 清理环境
echo "🧹 清理Docker环境..."
docker-compose -f docker-compose-minimal.yml down --remove-orphans
docker system prune -f

# 检查本地服务
echo "🔍 检查本地服务..."

# Redis检查
if redis-cli ping >/dev/null 2>&1; then
    echo "✅ Redis运行正常"
else
    echo "❌ Redis未运行，启动Redis..."
    brew services start redis
fi

# Ollama检查
if curl -s http://localhost:11434/api/tags >/dev/null 2>&1; then
    echo "✅ Ollama运行正常"
else
    echo "❌ Ollama未运行，请启动Ollama服务"
    echo "运行: ollama serve"
fi

# PostgreSQL检查
if pg_isready -h localhost -p 5432 >/dev/null 2>&1; then
    echo "✅ PostgreSQL运行正常"
else
    echo "❌ PostgreSQL未运行，启动PostgreSQL..."
    brew services start postgresql
fi

echo "⏳ 等待服务启动..."
sleep 5

# 构建并启动应用
echo "🔨 构建应用..."
docker-compose -f docker-compose-minimal.yml build

echo "🚀 启动应用..."
docker-compose -f docker-compose-minimal.yml up -d

# 查看状态
echo "📊 查看状态..."
docker-compose -f docker-compose-minimal.yml ps

# 查看日志
echo "📋 查看应用日志..."
docker-compose -f docker-compose-minimal.yml logs --tail=20

# 健康检查
echo "⏳ 等待应用启动..."
sleep 20

echo "🔍 健康检查..."
if curl -f http://localhost:8000/api/v1/health; then
    echo ""
    echo "✅ 部署成功！"
    echo "📍 访问地址: http://localhost:8000/docs"
else
    echo ""
    echo "❌ 健康检查失败，查看日志："
    docker-compose -f docker-compose-minimal.yml logs
fi