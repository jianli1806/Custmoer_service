import time
import logging
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp
from prometheus_client import Counter, Histogram, Gauge
import uuid

logger = logging.getLogger(__name__)

# Prometheus指标
REQUEST_COUNT = Counter(
    'http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status']
)

REQUEST_DURATION = Histogram(
    'http_request_duration_seconds',
    'HTTP request duration in seconds',
    ['method', 'endpoint']
)

ACTIVE_CONNECTIONS = Gauge(
    'http_active_connections',
    'Active HTTP connections'
)

class MonitoringMiddleware(BaseHTTPMiddleware):
    """监控中间件"""
    
    def __init__(self, app: ASGIApp):
        super().__init__(app)
        self.active_connections = 0
    
    async def dispatch(self, request: Request, call_next) -> Response:
        # 增加活跃连接数
        ACTIVE_CONNECTIONS.inc()
        self.active_connections += 1
        
        # 记录请求开始时间
        start_time = time.time()
        
        # 生成请求ID
        request_id = str(uuid.uuid4())[:8]
        
        # 记录请求信息
        logger.info(f"Request started: {request_id} {request.method} {request.url.path}")
        
        try:
            # 处理请求
            response = await call_next(request)
            
            # 计算处理时间
            process_time = time.time() - start_time
            
            # 记录Prometheus指标
            REQUEST_COUNT.labels(
                method=request.method,
                endpoint=request.url.path,
                status=response.status_code
            ).inc()
            
            REQUEST_DURATION.labels(
                method=request.method,
                endpoint=request.url.path
            ).observe(process_time)
            
            # 添加响应头
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Process-Time"] = str(process_time)
            
            # 记录请求完成
            logger.info(f"Request completed: {request_id} {response.status_code} "
                       f"in {process_time:.3f}s")
            
            return response
            
        except Exception as e:
            # 记录错误
            process_time = time.time() - start_time
            logger.error(f"Request failed: {request_id} {request.method} "
                        f"{request.url.path} - {str(e)} in {process_time:.3f}s")
            
            REQUEST_COUNT.labels(
                method=request.method,
                endpoint=request.url.path,
                status=500
            ).inc()
            
            raise
        
        finally:
            # 减少活跃连接数
            ACTIVE_CONNECTIONS.dec()
            self.active_connections -= 1

# class CORSMiddleware:
#     """CORS中间件"""
    
#     def __init__(self, app: ASGIApp):
#         self.app = app
    
#     async def __call__(self, scope, receive, send):
#         if scope["type"] != "http":
#             await self.app(scope, receive, send)
#             return
        
#         request = Request(scope, receive)
        
#         if request.method == "OPTIONS":
#             response = Response()
#             response.headers["Access-Control-Allow-Origin"] = "*"
#             response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
#             response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
#             await response(scope, receive, send)
#             return
        
#         async def send_wrapper(message):
#             if message["type"] == "http.response.start":
#                 headers = dict(message.get("headers", []))
#                 headers[b"access-control-allow-origin"] = b"*"
#                 headers[b"access-control-allow-methods"] = b"GET, POST, PUT, DELETE, OPTIONS"
#                 headers[b"access-control-allow-headers"] = b"Content-Type, Authorization"
#                 message["headers"] = list(headers.items())
#             await send(message)
        
#         await self.app(scope, receive, send_wrapper)