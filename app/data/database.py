from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import sessionmaker
from contextlib import asynccontextmanager
from typing import AsyncGenerator, List, Optional
import logging
from app.config.settings import settings
from app.data.models import Base, Order, Product, FAQ, ChatLog, OrderInfo, ProductInfo

logger = logging.getLogger(__name__)

class DatabaseManager:
    def __init__(self):
        self.engine = create_async_engine(
            settings.DATABASE_URL,
            echo=settings.DEBUG,
            pool_size=10,
            max_overflow=20,
            pool_pre_ping=True
        )
        self.async_session = async_sessionmaker(
            self.engine, 
            class_=AsyncSession, 
            expire_on_commit=False
        )
    
    async def init_db(self):
        """初始化数据库表"""
        try:
            async with self.engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
            logger.info("Database initialized successfully")
        except Exception as e:
            logger.error(f"Database initialization failed: {e}")
            raise
    
    @asynccontextmanager
    async def get_session(self) -> AsyncGenerator[AsyncSession, None]:
        """获取数据库会话"""
        async with self.async_session() as session:
            try:
                yield session
            except Exception as e:
                await session.rollback()
                logger.error(f"Database session error: {e}")
                raise
            finally:
                await session.close()
    
    async def close(self):
        """关闭数据库连接"""
        await self.engine.dispose()

class OrderRepository:
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
    
    async def get_order_by_number(self, order_number: str) -> Optional[OrderInfo]:
        """根据订单号查询订单信息"""
        async with self.db_manager.get_session() as session:
            from sqlalchemy import select
            
            stmt = select(Order).where(Order.order_number == order_number)
            result = await session.execute(stmt)
            order = result.scalar_one_or_none()
            
            if order:
                return OrderInfo(
                    order_number=order.order_number,
                    status=order.status,
                    total_amount=order.total_amount,
                    created_at=order.created_at
                )
            return None
    
    async def get_orders_by_customer(self, customer_id: int) -> List[OrderInfo]:
        """根据客户ID查询订单列表"""
        async with self.db_manager.get_session() as session:
            from sqlalchemy import select
            
            stmt = select(Order).where(Order.customer_id == customer_id)
            result = await session.execute(stmt)
            orders = result.scalars().all()
            
            return [
                OrderInfo(
                    order_number=order.order_number,
                    status=order.status,
                    total_amount=order.total_amount,
                    created_at=order.created_at
                )
                for order in orders
            ]
    
    async def create_sample_orders(self):
        """创建示例订单数据"""
        sample_orders = [
            Order(
                order_number="ORD20240101001",
                customer_id=1001,
                status="已发货",
                total_amount=299.99
            ),
            Order(
                order_number="ORD20240101002", 
                customer_id=1001,
                status="处理中",
                total_amount=159.50
            ),
            Order(
                order_number="ORD20240101003",
                customer_id=1002, 
                status="已完成",
                total_amount=89.99
            )
        ]
        
        async with self.db_manager.get_session() as session:
            from sqlalchemy import select
            
            for order in sample_orders:
                # 修复：正确查询是否存在相同订单号的记录
                stmt = select(Order).where(Order.order_number == order.order_number)
                result = await session.execute(stmt)
                existing = result.scalar_one_or_none()
                
                if not existing:
                    session.add(order)
            
            await session.commit()
            logger.info("Sample orders created")

class ProductRepository:
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
    
    async def search_products(self, keyword: str, category: Optional[str] = None) -> List[ProductInfo]:
        """搜索商品"""
        async with self.db_manager.get_session() as session:
            from sqlalchemy import select, or_
            
            stmt = select(Product).where(Product.is_active == True)
            
            # 关键词搜索
            if keyword:
                stmt = stmt.where(
                    or_(
                        Product.name.ilike(f"%{keyword}%"),
                        Product.description.ilike(f"%{keyword}%")
                    )
                )
            
            # 类别过滤
            if category:
                stmt = stmt.where(Product.category == category)
            
            result = await session.execute(stmt)
            products = result.scalars().all()
            
            return [
                ProductInfo(
                    name=product.name,
                    category=product.category,
                    price=product.price,
                    description=product.description,
                    stock=product.stock
                )
                for product in products
            ]
    
    async def create_sample_products(self):
        """创建示例商品数据"""
        sample_products = [
            Product(
                name="iPhone 15 Pro",
                category="电子产品",
                price=7999.00,
                description="Apple最新款智能手机，搭载A17 Pro芯片",
                stock=50
            ),
            Product(
                name="MacBook Air M2",
                category="电子产品", 
                price=8999.00,
                description="轻薄便携笔记本电脑，适合办公学习",
                stock=30
            ),
            Product(
                name="AirPods Pro",
                category="配件",
                price=1899.00,
                description="主动降噪无线耳机",
                stock=100
            )
        ]
        
        async with self.db_manager.get_session() as session:
            from sqlalchemy import select
            
            for product in sample_products:
                # 修复：正确查询是否已存在相同名称的商品
                stmt = select(Product).where(Product.name == product.name)
                result = await session.execute(stmt)
                existing = result.scalar_one_or_none()
                
                if not existing:
                    session.add(product)
            
            await session.commit()
            logger.info("Sample products created")

class FAQRepository:
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
    
    async def get_all_faqs(self) -> List[FAQ]:
        """获取所有FAQ"""
        async with self.db_manager.get_session() as session:
            from sqlalchemy import select
            
            stmt = select(FAQ).where(FAQ.is_active == True).order_by(FAQ.priority.desc())
            result = await session.execute(stmt)
            return result.scalars().all()
    
    async def create_sample_faqs(self):
        """创建示例FAQ数据"""
        sample_faqs = [
            FAQ(
                question="如何查询订单状态？",
                answer="您可以通过订单号查询订单状态。请提供您的订单号，我会帮您查询最新的物流信息。",
                category="订单相关",
                priority=5
            ),
            FAQ(
                question="退货退款流程是什么？",
                answer="退货退款流程：1. 在订单详情页申请退货 2. 填写退货原因 3. 等待审核通过 4. 寄回商品 5. 收货检验后退款到原支付方式，一般3-7个工作日到账。",
                category="退货退款",
                priority=5
            ),
            FAQ(
                question="支持哪些支付方式？",
                answer="我们支持支付宝、微信支付、银行卡支付、Apple Pay等多种支付方式。所有支付都经过加密处理，安全可靠。",
                category="支付相关",
                priority=3
            ),
            FAQ(
                question="配送时间需要多久？",
                answer="正常情况下，现货商品1-2个工作日发货，发货后1-3个工作日送达。偏远地区可能需要额外1-2天。您可以在订单页面查看详细的物流信息。",
                category="物流配送",
                priority=4
            )
        ]
        
        async with self.db_manager.get_session() as session:
            from sqlalchemy import select
            
            for faq in sample_faqs:
                # 修复：正确查询是否已存在相同问题
                stmt = select(FAQ).where(FAQ.question == faq.question)
                result = await session.execute(stmt)
                existing = result.scalar_one_or_none()
                
                if not existing:
                    session.add(faq)
            
            await session.commit()
            logger.info("Sample FAQs created")

class ChatLogRepository:
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
    
    async def save_chat_log(
        self, 
        session_id: str, 
        user_query: str, 
        bot_response: str,
        intent: Optional[str] = None,
        retrieval_method: str = "unknown",
        response_time: float = 0.0
    ):
        """保存对话日志"""
        async with self.db_manager.get_session() as session:
            chat_log = ChatLog(
                session_id=session_id,
                user_query=user_query,
                bot_response=bot_response,
                intent=intent,
                retrieval_method=retrieval_method,
                response_time=response_time
            )
            session.add(chat_log)
            await session.commit()

# 全局数据库管理器实例
db_manager = DatabaseManager()
order_repo = OrderRepository(db_manager)
product_repo = ProductRepository(db_manager)
faq_repo = FAQRepository(db_manager)
chat_log_repo = ChatLogRepository(db_manager)