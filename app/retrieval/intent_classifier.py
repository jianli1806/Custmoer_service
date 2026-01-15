import re
from typing import Dict, List, Optional, Tuple
from enum import Enum
import logging

logger = logging.getLogger(__name__)

class Intent(str, Enum):
    ORDER_STATUS = "order_status"
    LOGISTICS = "logistics" 
    REFUND = "refund"
    PRODUCT_INFO = "product_info"
    COMPLAINT = "complaint"
    GENERAL_FAQ = "general_faq"
    UNKNOWN = "unknown"

class IntentClassifier:
    def __init__(self):
        # 定义意图识别规则
        self.intent_patterns = {
            Intent.ORDER_STATUS: [
                r'订单.*状态',
                r'订单.*进度', 
                r'订单.*查询',
                r'订单.*情况',
                r'订单号.*\d+',
                r'我的订单',
                r'order.*status',
                r'check.*order',
                r'ORD\d+'
            ],
            Intent.LOGISTICS: [
                r'物流.*信息',
                r'配送.*进度',
                r'快递.*查询',
                r'发货.*时间',
                r'什么时候.*到',
                r'什么时候.*送达',
                r'tracking',
                r'delivery.*status',
                r'shipping'
            ],
            Intent.REFUND: [
                r'退款.*申请',
                r'退货.*流程',
                r'取消.*订单',
                r'不想要了',
                r'退钱',
                r'退货',
                r'refund',
                r'return.*policy',
                r'cancel.*order'
            ],
            Intent.PRODUCT_INFO: [
                r'商品.*介绍',
                r'产品.*详情',
                r'价格.*多少',
                r'库存.*查询',
                r'有.*货吗',
                r'iPhone',
                r'MacBook',
                r'AirPods',
                r'product.*info',
                r'price.*check',
                r'stock.*available'
            ],
            Intent.COMPLAINT: [
                r'投诉.*建议',
                r'质量.*问题',
                r'服务.*态度',
                r'不满意',
                r'complaint',
                r'feedback',
                r'dissatisfied'
            ]
        }
        
        # 编译正则表达式以提高性能
        self.compiled_patterns = {}
        for intent, patterns in self.intent_patterns.items():
            self.compiled_patterns[intent] = [
                re.compile(pattern, re.IGNORECASE) 
                for pattern in patterns
            ]
    
    async def classify(self, query: str) -> Tuple[Intent, float]:
        """
        分类用户查询意图
        
        Args:
            query: 用户输入的查询文本
            
        Returns:
            Tuple[Intent, float]: 意图和置信度
        """
        try:
            query = query.strip()
            
            # 存储每个意图的匹配分数
            intent_scores = {}
            
            for intent, patterns in self.compiled_patterns.items():
                score = 0
                matches = 0
                
                for pattern in patterns:
                    if pattern.search(query):
                        matches += 1
                        score += 1
                
                if matches > 0:
                    # 计算置信度：匹配数量 / 总模式数量
                    confidence = min(matches / len(patterns) * 2, 1.0)  # 限制最大为1.0
                    intent_scores[intent] = confidence
            
            if intent_scores:
                # 返回得分最高的意图
                best_intent = max(intent_scores, key=intent_scores.get)
                confidence = intent_scores[best_intent]
                
                logger.info(f"Classified intent: {best_intent} (confidence: {confidence:.2f})")
                return best_intent, confidence
            else:
                logger.info("No specific intent detected, using general FAQ")
                return Intent.GENERAL_FAQ, 0.1
                
        except Exception as e:
            logger.error(f"Intent classification failed: {e}")
            return Intent.UNKNOWN, 0.0
    
    def extract_entities(self, query: str, intent: Intent) -> Dict[str, str]:
        """
        根据意图提取实体信息
        
        Args:
            query: 用户查询
            intent: 分类得到的意图
            
        Returns:
            Dict[str, str]: 提取的实体字典
        """
        entities = {}
        
        try:
            if intent == Intent.ORDER_STATUS:
                # 提取订单号
                order_patterns = [
                    r'订单号[：:]\s*(\w+)',
                    r'订单[：:]?\s*(ORD\w*\d+)',
                    r'(ORD\d{8,})',  # ORD开头的订单号
                    r'(\d{10,})',  # 10位以上数字
                    r'([A-Z]{2}\d{8,})'  # 字母+数字组合
                ]
                
                for pattern in order_patterns:
                    match = re.search(pattern, query, re.IGNORECASE)
                    if match:
                        entities['order_number'] = match.group(1)
                        break
            
            elif intent == Intent.PRODUCT_INFO:
                # 提取商品名称
                product_patterns = [
                    r'(iPhone\s*[\d\w\s]*)',
                    r'(MacBook\s*[\w\s]*)',
                    r'(AirPods\s*[\w\s]*)',
                ]
                
                for pattern in product_patterns:
                    match = re.search(pattern, query, re.IGNORECASE)
                    if match:
                        entities['product_name'] = match.group(1).strip()
                        break
                
                # 如果没有匹配到具体产品，使用整个查询去掉无关词汇
                if 'product_name' not in entities:
                    cleaned_query = re.sub(r'(商品|产品|价格|多少|介绍|详情)', '', query).strip()
                    if cleaned_query:
                        entities['product_name'] = cleaned_query
            
            elif intent == Intent.LOGISTICS:
                # 提取快递单号
                tracking_patterns = [
                    r'快递单号[：:]\s*(\w+)',
                    r'运单号[：:]\s*(\w+)',
                    r'tracking[：:]\s*(\w+)'
                ]
                
                for pattern in tracking_patterns:
                    match = re.search(pattern, query, re.IGNORECASE)
                    if match:
                        entities['tracking_number'] = match.group(1)
                        break
            
            logger.debug(f"Extracted entities for {intent}: {entities}")
            
        except Exception as e:
            logger.error(f"Entity extraction failed: {e}")
        
        return entities
    
    def get_search_keywords(self, query: str, intent: Intent) -> List[str]:
        """
        根据意图生成搜索关键词
        
        Args:
            query: 用户查询
            intent: 分类意图
            
        Returns:
            List[str]: 搜索关键词列表
        """
        # 基础关键词
        keywords = [query]
        
        # 根据意图添加相关关键词
        intent_keywords = {
            Intent.ORDER_STATUS: ["订单状态", "订单查询", "order status"],
            Intent.LOGISTICS: ["物流信息", "配送进度", "delivery tracking"],
            Intent.REFUND: ["退款流程", "退货政策", "refund policy"],
            Intent.PRODUCT_INFO: ["商品信息", "产品详情", "product info"],
            Intent.COMPLAINT: ["投诉处理", "客服反馈", "complaint handling"],
            Intent.GENERAL_FAQ: ["常见问题", "帮助中心", "FAQ"]
        }
        
        if intent in intent_keywords:
            keywords.extend(intent_keywords[intent])
        
        return keywords

# 全局意图分类器实例
intent_classifier = IntentClassifier()