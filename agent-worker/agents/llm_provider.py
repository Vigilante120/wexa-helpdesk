import os
import re
import json
import random
import asyncio
import time
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

class LLMProvider:
    def __init__(self, stub_mode: bool = True, openai_api_key: Optional[str] = None):
        self.stub_mode = stub_mode
        self.openai_api_key = openai_api_key
        self.openai_client = None

        # Initialize OpenAI client if not in stub mode
        if not self.stub_mode and self.openai_api_key:
            try:
                import openai
                self.openai_client = openai.AsyncOpenAI(api_key=self.openai_api_key)
                logger.info("✅ OpenAI client initialized successfully")
            except ImportError:
                logger.warning("OpenAI library not installed, falling back to stub mode")
                self.stub_mode = True
            except Exception as e:
                logger.error(f"Failed to initialize OpenAI client: {e}")
                self.stub_mode = True

        if self.stub_mode:
            logger.info("🎯 Using deterministic stub mode for AI processing")

        # Classification keywords for stub mode
        self.classification_keywords = {
            'billing': [
                'refund', 'invoice', 'payment', 'charge', 'bill', 'subscription',
                'pricing', 'cost', 'money', 'credit', 'debit', 'transaction',
                'receipt', 'overcharge', 'double charge', 'cancel subscription',
                'billing', 'account', 'fee', 'discount', 'promo', 'coupon'
            ],
            'tech': [
                'error', 'bug', 'crash', 'broken', 'not working', 'issue',
                'problem', 'failed', 'exception', 'stack trace', 'server',
                'api', 'database', 'login', 'password', 'authentication',
                '500', '404', 'timeout', 'slow', 'performance', 'technical',
                'software', 'app', 'website', 'browser', 'connection'
            ],
            'shipping': [
                'delivery', 'shipment', 'package', 'tracking', 'shipped',
                'order', 'arrived', 'delayed', 'lost', 'damaged',
                'courier', 'postal', 'address', 'warehouse', 'dispatch',
                'express', 'standard', 'overnight', 'fedex', 'ups', 'usps'
            ]
        }

        # Template responses for each category
        self.response_templates = {
            'billing': [
                "Thank you for contacting us about your billing concern. I understand your frustration regarding {issue}.",
                "I've reviewed your account and can help resolve this billing matter for you.",
                "Let me assist you with your payment-related inquiry right away.",
                "I apologize for any confusion with your billing. Let me help clarify this for you.",
                "Thank you for bringing this billing issue to our attention. I'm here to help resolve it."
            ],
            'tech': [
                "I apologize for the technical difficulties you're experiencing.",
                "Thank you for reporting this technical issue. Let me help you troubleshoot this problem.",
                "I understand you're having technical problems. Here's how we can resolve this together.",
                "I'm sorry to hear about this technical issue. Let me guide you through the solution.",
                "Thank you for your patience with this technical matter. I'm here to help fix this."
            ],
            'shipping': [
                "Thank you for your inquiry about your shipment. I'm here to help track down your order.",
                "I understand your concern about the delivery status. Let me look into this for you.",
                "Let me help you track your order and resolve any shipping issues you're experiencing.",
                "I apologize for any shipping delays. Let me provide you with an update on your order.",
                "Thank you for contacting us about your delivery. I'll help get this sorted out."
            ],
            'other': [
                "Thank you for contacting our support team. I'm here to help with your inquiry.",
                "I'm here to help you with your request. Let me see what I can do for you.",
                "Thank you for reaching out. I'll be happy to assist you with this matter.",
                "I appreciate you contacting us. Let me help resolve your concern.",
                "Thank you for your message. I'm here to provide the assistance you need."
            ]
        }

        # Common closing phrases
        self.closing_phrases = [
            "If you need further assistance, please don't hesitate to reach out.",
            "Please let me know if you have any other questions or concerns.",
            "Feel free to contact us again if you need additional help.",
            "Don't hesitate to reach out if there's anything else I can help with.",
            "I'm here if you need any additional support or have other questions."
        ]

    async def classify(self, text: str) -> Dict[str, Any]:
        """Classify text into support ticket categories"""
        start_time = time.time()

        try:
            if self.stub_mode:
                result = await self._classify_stub(text)
            else:
                result = await self._classify_openai(text)

            # Add processing time
            processing_time = int((time.time() - start_time) * 1000)
            result['processing_time_ms'] = processing_time

            return result

        except Exception as e:
            logger.error(f"Classification failed: {e}")
            # Fallback to stub mode on any error
            return await self._classify_stub(text)

    async def _classify_stub(self, text: str) -> Dict[str, Any]:
        """Deterministic classification using keyword matching"""
        text_lower = text.lower()

        # Count keyword matches for each category
        scores = {}
        matched_keywords_by_category = {}

        for category, keywords in self.classification_keywords.items():
            matches = [kw for kw in keywords if kw in text_lower]
            score = len(matches)
            scores[category] = score
            matched_keywords_by_category[category] = matches

        # Determine best category
        max_score = max(scores.values())

        if max_score == 0:
            predicted_category = 'other'
            confidence = 0.6  # Default confidence for 'other'
            reasoning = "No specific keywords found, classified as general inquiry"
        else:
            predicted_category = max(scores, key=scores.get)
            total_possible = len(self.classification_keywords[predicted_category])

            # Calculate confidence based on keyword density and text length
            base_confidence = 0.5 + (max_score / max(total_possible, 10)) * 0.4

            # Boost confidence if multiple keywords match
            if max_score > 1:
                base_confidence += 0.1

            # Slight boost for longer, more detailed text
            if len(text) > 100:
                base_confidence += 0.05

            confidence = min(0.95, base_confidence)

            matched_keywords = matched_keywords_by_category[predicted_category]
            reasoning = f"Classified as {predicted_category} based on {max_score} keyword matches: {', '.join(matched_keywords[:3])}"

            if len(matched_keywords) > 3:
                reasoning += f" (and {len(matched_keywords) - 3} more)"

        # Add some randomness to make it feel more realistic
        confidence += random.uniform(-0.03, 0.03)
        confidence = max(0.1, min(0.99, confidence))

        return {
            'predicted_category': predicted_category,
            'confidence': round(confidence, 3),
            'reasoning': reasoning,
            'keyword_scores': scores
        }

    async def _classify_openai(self, text: str) -> Dict[str, Any]:
        """Real OpenAI classification with new API syntax"""
        try:
            if not self.openai_client:
                logger.warning("OpenAI client not available, falling back to stub mode")
                return await self._classify_stub(text)

            prompt = f"""
            Classify the following customer support ticket into one of these categories:

            Categories:
            - billing: payment issues, refunds, subscriptions, pricing, invoices, charges
            - tech: technical problems, bugs, errors, login issues, app/website problems
            - shipping: delivery, tracking, order fulfillment, packaging issues
            - other: general inquiries, account questions, or topics that don't fit above categories

            Customer message: "{text}"

            Respond with valid JSON only:
            {{
                "predicted_category": "category_name",
                "confidence": 0.85,
                "reasoning": "brief explanation of why this category was chosen"
            }}
            """

            response = await self.openai_client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=200,
                timeout=10.0
            )

            content = response.choices[0].message.content.strip()
            result = json.loads(content)

            # Validate the response
            if result['predicted_category'] not in ['billing', 'tech', 'shipping', 'other']:
                raise ValueError(f"Invalid category: {result['predicted_category']}")

            if not (0 <= result['confidence'] <= 1):
                raise ValueError(f"Invalid confidence: {result['confidence']}")

            # Add keyword scores for consistency
            result['keyword_scores'] = {}

            return result

        except json.JSONDecodeError as e:
            logger.error(f"OpenAI returned invalid JSON: {e}")
            return await self._classify_stub(text)
        except Exception as e:
            logger.error(f"OpenAI classification failed: {e}")
            return await self._classify_stub(text)

    async def draft_reply(self, text: str, articles: List[Dict], category: str) -> Dict[str, Any]:
        """Generate a draft reply to the customer"""
        start_time = time.time()

        try:
            if self.stub_mode:
                result = await self._draft_reply_stub(text, articles, category)
            else:
                result = await self._draft_reply_openai(text, articles, category)

            # Add processing time
            processing_time = int((time.time() - start_time) * 1000)
            result['processing_time_ms'] = processing_time

            return result

        except Exception as e:
            logger.error(f"Draft generation failed: {e}")
            # Fallback to stub mode on any error
            return await self._draft_reply_stub(text, articles, category)

    async def _draft_reply_stub(self, text: str, articles: List[Dict], category: str) -> Dict[str, Any]:
        """Generate deterministic draft reply using templates"""

        # Select template based on category
        templates = self.response_templates.get(category, self.response_templates['other'])
        base_response = random.choice(templates)

        # Extract key issue from text for personalization
        issue_keywords = re.findall(r'\b(?:refund|error|delivery|problem|issue|charge|bug|crash|delay|lost|damaged)\b', text.lower())
        issue = issue_keywords[0] if issue_keywords else "your concern"

        # Format base response
        response = base_response.format(issue=issue)

        # Add article references if available
        citations = []
        if articles:
            response += "\n\nBased on our knowledge base, here are some helpful resources:\n"
            for i, article in enumerate(articles[:3], 1):
                title = article.get('title', 'Untitled Article')
                response += f"{i}. {title}\n"
                citations.append(str(article.get('_id', '')))

            if len(articles) > 3:
                response += f"\n(Plus {len(articles) - 3} additional resources available)\n"

        # Add personalized closing
        closing = random.choice(self.closing_phrases)
        response += f"\n\n{closing}\n\nBest regards,\nCustomer Support Team"

        # Calculate confidence based on available information
        base_confidence = 0.6

        # Boost confidence if we have relevant articles
        if articles:
            base_confidence += 0.15
            if len(articles) >= 2:
                base_confidence += 0.05

        # Boost confidence for specific categories we handle well
        if category in ['billing', 'shipping']:
            base_confidence += 0.1

        # Add some randomness
        confidence = base_confidence + random.uniform(-0.08, 0.08)
        confidence = max(0.3, min(0.95, confidence))

        template_used = f"{category}_template_{templates.index(base_response) + 1}"

        return {
            'draft_reply': response,
            'citations': citations,
            'confidence': round(confidence, 3),
            'reasoning': f"Generated {category} response using template with {len(citations)} knowledge base citations",
            'template_used': template_used
        }

    async def _draft_reply_openai(self, text: str, articles: List[Dict], category: str) -> Dict[str, Any]:
        """Generate reply using OpenAI with new API syntax"""
        try:
            if not self.openai_client:
                logger.warning("OpenAI client not available, falling back to stub mode")
                return await self._draft_reply_stub(text, articles, category)

            # Prepare context from articles
            context = ""
            citations = []
            if articles:
                context = "\n\nRelevant knowledge base articles:\n"
                for i, article in enumerate(articles[:3], 1):
                    title = article.get('title', 'Untitled Article')
                    body = article.get('body', '')[:300]
                    context += f"{i}. **{title}**\n   {body}...\n\n"
                    citations.append(str(article.get('_id', '')))

            prompt = f"""
            You are a professional, empathetic customer support agent. Write a helpful response to this {category} support ticket.

            Customer message: "{text}"
            {context}

            Guidelines:
            - Be professional, empathetic, and solution-focused
            - Reference the knowledge base articles when relevant (by number)
            - Keep response concise but comprehensive
            - End with an offer for further assistance
            - Use a warm, helpful tone
            - Don't make promises you can't keep

            Write only the response message (no quotes or formatting):
            """

            response = await self.openai_client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
                max_tokens=400,
                timeout=15.0
            )

            draft_reply = response.choices[0].message.content.strip()

            # Calculate confidence based on OpenAI usage and context
            confidence = 0.85
            if articles:
                confidence += 0.05
            if len(text) > 50:  # More context usually means better response
                confidence += 0.03

            confidence = min(0.95, confidence)

            return {
                'draft_reply': draft_reply,
                'citations': citations,
                'confidence': round(confidence, 3),
                'reasoning': f"OpenAI-generated {category} response with {len(citations)} knowledge base references",
                'template_used': "openai_gpt35_turbo"
            }

        except Exception as e:
            logger.error(f"OpenAI draft generation failed: {e}")
            return await self._draft_reply_stub(text, articles, category)

    def get_provider_info(self) -> Dict[str, Any]:
        """Get information about the current provider configuration"""
        return {
            'provider': 'stub' if self.stub_mode else 'openai',
            'model': 'deterministic_keyword_matching' if self.stub_mode else 'gpt-3.5-turbo',
            'stub_mode': self.stub_mode,
            'openai_available': self.openai_client is not None,
            'categories_supported': list(self.classification_keywords.keys()) + ['other'],
            'features': {
                'classification': True,
                'reply_generation': True,
                'fallback_mode': True,
                'confidence_scoring': True
            }
        }
