-- 创建数据库（如果不存在）
CREATE DATABASE IF NOT EXISTS customer_service;

-- 设置时区
SET timezone = 'UTC';

-- 创建扩展（如果需要）
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";