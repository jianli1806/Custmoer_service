import asyncio
import logging
from app.data.database import db_manager, order_repo, product_repo, faq_repo

# 设置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def init_database():
    """初始化数据库和示例数据"""
    try:
        logger.info("开始初始化数据库...")
        
        # 创建表
        await db_manager.init_db()
        
        # 创建示例数据
        await order_repo.create_sample_orders()
        await product_repo.create_sample_products()
        await faq_repo.create_sample_faqs()
        
        logger.info("✅ 数据库初始化完成!")
        
    except Exception as e:
        logger.error(f"❌ 数据库初始化失败: {e}")
    finally:
        await db_manager.close()

if __name__ == "__main__":
    asyncio.run(init_database())