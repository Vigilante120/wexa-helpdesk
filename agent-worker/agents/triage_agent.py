import asyncio
import logging
import time
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional
from bson import ObjectId

from models.agent_models import ClassificationResult, RetrievalResult, DraftResult, DecisionResult
from agents.llm_provider import LLMProvider

logger = logging.getLogger(__name__)

class TriageAgent:
    def __init__(self, database, llm_provider: LLMProvider):
        self.database = database
        self.llm_provider = llm_provider

        logger.info(f"🤖 TriageAgent initialized with {llm_provider.get_provider_info()['provider']} provider")

    async def process_ticket(self, ticket_id: str, trace_id: str):
        """Main triage workflow - orchestrates the complete AI processing pipeline"""
        workflow_start = time.time()

        try:
            logger.info(f"🎯 Starting triage workflow for ticket {ticket_id} [trace: {trace_id}]")

            # Step 1: Get ticket details
            ticket = await self._get_ticket(ticket_id)
            if not ticket:
                raise Exception(f"Ticket {ticket_id} not found in database")

            logger.info(f"📋 Retrieved ticket: '{ticket['title'][:50]}...'")

            # Step 2: Plan the workflow
            plan = await self._create_plan(ticket)
            await self._log_audit(ticket_id, trace_id, "system", "AGENT_PLANNING", {
                "plan": plan,
                "ticket_category": ticket.get('category', 'unknown')
            })

            # Step 3: Classify the ticket
            logger.info("🔍 Starting ticket classification...")
            classification = await self.classify_ticket(f"{ticket['title']} {ticket['description']}")

            await self._log_audit(ticket_id, trace_id, "system", "AGENT_CLASSIFIED", {
                "predicted_category": classification.predicted_category,
                "confidence": classification.confidence,
                "original_category": ticket.get('category', 'unknown'),
                "processing_time_ms": classification.processing_time_ms
            })

            logger.info(f"📊 Classification: {classification.predicted_category} (confidence: {classification.confidence:.3f})")

            # Step 4: Retrieve relevant articles
            logger.info("📚 Retrieving knowledge base articles...")
            retrieval = await self.retrieve_articles(f"{ticket['title']} {ticket['description']}")

            await self._log_audit(ticket_id, trace_id, "system", "KB_RETRIEVED", {
                "articles_found": len(retrieval.articles),
                "query": retrieval.query,
                "search_method": retrieval.search_method,
                "processing_time_ms": retrieval.processing_time_ms
            })

            logger.info(f"📖 Retrieved {len(retrieval.articles)} relevant articles")

            # Step 5: Draft reply
            logger.info("✏️ Generating draft response...")
            draft = await self.draft_reply(
                f"{ticket['title']} {ticket['description']}",
                retrieval.articles,
                classification.predicted_category
            )

            await self._log_audit(ticket_id, trace_id, "system", "DRAFT_GENERATED", {
                "draft_length": len(draft.draft_reply),
                "citations_count": len(draft.citations),
                "confidence": draft.confidence,
                "template_used": draft.template_used,
                "processing_time_ms": draft.processing_time_ms
            })

            logger.info(f"📝 Draft generated (length: {len(draft.draft_reply)} chars, confidence: {draft.confidence:.3f})")

            # Step 6: Make decision
            logger.info("🎯 Making auto-close decision...")
            decision = await self._make_decision(classification.confidence, draft.confidence)

            # Step 7: Create and save suggestion
            suggestion = await self._create_suggestion(
                ticket_id, trace_id, classification, retrieval, draft, decision
            )

            logger.info(f"💾 Suggestion created with ID: {suggestion['_id']}")

            # Step 8: Auto-close or assign to human
            if decision.auto_close:
                logger.info("✅ Auto-closing ticket based on high confidence")
                await self._auto_close_ticket(ticket_id, trace_id, suggestion)
            else:
                logger.info("👤 Assigning ticket to human agent for review")
                await self._assign_to_human(ticket_id, trace_id)

            total_time = int((time.time() - workflow_start) * 1000)
            logger.info(f"🎉 Triage workflow completed for ticket {ticket_id} in {total_time}ms")

            # Log final workflow summary
            await self._log_audit(ticket_id, trace_id, "system", "WORKFLOW_COMPLETED", {
                "total_processing_time_ms": total_time,
                "final_status": "resolved" if decision.auto_close else "waiting_human",
                "confidence_scores": {
                    "classification": classification.confidence,
                    "draft": draft.confidence,
                    "combined": decision.combined_confidence
                }
            })

        except Exception as e:
            total_time = int((time.time() - workflow_start) * 1000)
            error_msg = str(e)
            logger.error(f"❌ Triage workflow failed for ticket {ticket_id}: {error_msg}")

            await self._log_audit(ticket_id, trace_id, "system", "AGENT_ERROR", {
                "error": error_msg,
                "error_type": type(e).__name__,
                "processing_time_ms": total_time
            })
            raise

    async def classify_ticket(self, text: str) -> ClassificationResult:
        """Classify a ticket into predefined categories"""
        try:
            result = await self.llm_provider.classify(text)

            return ClassificationResult(
                predicted_category=result['predicted_category'],
                confidence=result['confidence'],
                reasoning=result['reasoning'],
                keyword_scores=result.get('keyword_scores', {}),
                processing_time_ms=result.get('processing_time_ms', 0)
            )
        except Exception as e:
            logger.error(f"Classification failed: {e}")
            # Return a safe fallback classification
            return ClassificationResult(
                predicted_category="other",
                confidence=0.5,
                reasoning=f"Classification failed: {str(e)}. Defaulted to 'other' category.",
                keyword_scores={},
                processing_time_ms=0
            )

    async def retrieve_articles(self, query: str, limit: int = 3) -> RetrievalResult:
        """Retrieve relevant knowledge base articles using multiple search strategies"""
        start_time = time.time()

        try:
            articles = []
            search_method = "text_search"

            # Strategy 1: MongoDB text search (primary)
            try:
                search_filter = {
                    'status': 'published',
                    '$text': {'$search': query}
                }

                pipeline = [
                    {'$match': search_filter},
                    {'$addFields': {'score': {'$meta': 'textScore'}}},
                    {'$sort': {'score': {'$meta': 'textScore'}}},
                    {'$limit': limit}
                ]

                async for article in self.database.articles.aggregate(pipeline):
                    articles.append(article)

                if articles:
                    logger.info(f"📍 Text search found {len(articles)} articles")

            except Exception as e:
                logger.warning(f"Text search failed: {e}")

            # Strategy 2: Keyword fallback if text search finds nothing
            if not articles:
                try:
                    keywords = [kw.strip().lower() for kw in query.lower().split() if len(kw.strip()) > 2]

                    if keywords:
                        fallback_filter = {
                            'status': 'published',
                            '$or': [
                                {'title': {'$regex': '|'.join(keywords), '$options': 'i'}},
                                {'tags': {'$in': keywords}},
                                {'body': {'$regex': '|'.join(keywords[:3]), '$options': 'i'}}  # Limit to first 3 keywords for performance
                            ]
                        }

                        async for article in self.database.articles.find(fallback_filter).limit(limit):
                            article['score'] = 0.5  # Default score for fallback
                            articles.append(article)

                        search_method = "keyword_fallback"
                        logger.info(f"📍 Keyword fallback found {len(articles)} articles")

                except Exception as e:
                    logger.warning(f"Keyword fallback search failed: {e}")

            # Strategy 3: Category-based search if still nothing found
            if not articles:
                try:
                    # Try to infer category and search by tags
                    category_keywords = {
                        'billing': ['billing', 'payment', 'refund'],
                        'tech': ['technical', 'error', 'bug'],
                        'shipping': ['shipping', 'delivery', 'order']
                    }

                    for category, tags in category_keywords.items():
                        if any(tag in query.lower() for tag in tags):
                            category_filter = {
                                'status': 'published',
                                'tags': category
                            }

                            async for article in self.database.articles.find(category_filter).limit(limit):
                                article['score'] = 0.3  # Lower score for category-based results
                                articles.append(article)

                            search_method = "category_based"
                            break

                    if articles:
                        logger.info(f"📍 Category-based search found {len(articles)} articles")

                except Exception as e:
                    logger.warning(f"Category-based search failed: {e}")

            processing_time = int((time.time() - start_time) * 1000)

            return RetrievalResult(
                articles=articles,
                query=query,
                total_found=len(articles),
                search_method=search_method,
                processing_time_ms=processing_time
            )

        except Exception as e:
            logger.error(f"Article retrieval completely failed: {e}")
            processing_time = int((time.time() - start_time) * 1000)

            return RetrievalResult(
                articles=[],
                query=query,
                total_found=0,
                search_method="failed",
                processing_time_ms=processing_time
            )

    async def draft_reply(self, text: str, articles: List[Dict], category: str) -> DraftResult:
        """Draft a response using the LLM provider"""
        try:
            result = await self.llm_provider.draft_reply(text, articles, category)

            return DraftResult(
                draft_reply=result['draft_reply'],
                citations=result['citations'],
                confidence=result['confidence'],
                reasoning=result['reasoning'],
                template_used=result.get('template_used', 'unknown'),
                processing_time_ms=result.get('processing_time_ms', 0)
            )
        except Exception as e:
            logger.error(f"Draft generation failed: {e}")
            # Return a safe fallback draft
            return DraftResult(
                draft_reply="Thank you for contacting us. We have received your inquiry and will review it carefully. Our team will get back to you as soon as possible with a detailed response.\n\nBest regards,\nCustomer Support Team",
                citations=[],
                confidence=0.3,
                reasoning=f"Draft generation failed: {str(e)}. Using fallback template.",
                template_used="error_fallback",
                processing_time_ms=0
            )

    async def _get_ticket(self, ticket_id: str) -> Optional[Dict]:
        """Get ticket from database with error handling"""
        try:
            return await self.database.tickets.find_one({'_id': ObjectId(ticket_id)})
        except Exception as e:
            logger.error(f"Failed to retrieve ticket {ticket_id}: {e}")
            return None

    async def _create_plan(self, ticket: Dict) -> List[str]:
        """Create processing plan based on ticket content"""
        base_plan = [
            "analyze_ticket_content",
            "classify_category",
            "retrieve_knowledge_base",
            "generate_draft_response",
            "calculate_confidence_scores",
            "make_auto_close_decision"
        ]

        # Add additional steps based on ticket properties
        if ticket.get('attachmentUrls'):
            base_plan.insert(1, "process_attachments")

        if ticket.get('priority') == 'urgent':
            base_plan.append("notify_human_agents")

        return base_plan

    async def _make_decision(self, classification_confidence: float, draft_confidence: float) -> DecisionResult:
        """Make intelligent auto-close decision with detailed reasoning"""
        try:
            # Get configuration from database
            config = await self.database.configs.find_one() or {}
            auto_close_enabled = config.get('autoCloseEnabled', True)
            global_threshold = config.get('confidenceThreshold', 0.78)
            category_thresholds = config.get('categoryThresholds', {})

            # Calculate combined confidence (weighted average)
            # Classification is slightly more important than draft quality
            combined_confidence = (classification_confidence * 0.6) + (draft_confidence * 0.4)

            # Determine applicable threshold
            threshold = global_threshold  # Default

            # Decision factors
            factors = []

            if not auto_close_enabled:
                auto_close = False
                factors.append("Auto-close disabled in configuration")
            else:
                factors.append(f"Auto-close enabled (threshold: {threshold})")

                # Apply threshold
                if combined_confidence >= threshold:
                    auto_close = True
                    factors.append(f"Combined confidence {combined_confidence:.3f} >= threshold {threshold}")
                else:
                    auto_close = False
                    factors.append(f"Combined confidence {combined_confidence:.3f} < threshold {threshold}")

                # Additional safety checks
                if classification_confidence < 0.5:
                    auto_close = False
                    factors.append("Classification confidence too low for auto-close")

                if draft_confidence < 0.4:
                    auto_close = False
                    factors.append("Draft quality confidence too low for auto-close")

            reasoning = f"Decision: {'AUTO_CLOSE' if auto_close else 'ASSIGN_TO_HUMAN'}. " + "; ".join(factors)

            return DecisionResult(
                auto_close=auto_close,
                combined_confidence=round(combined_confidence, 3),
                threshold=threshold,
                reasoning=reasoning,
                factors=factors
            )

        except Exception as e:
            logger.error(f"Decision making failed: {e}")
            # Safe fallback: never auto-close on errors
            return DecisionResult(
                auto_close=False,
                combined_confidence=0.0,
                threshold=0.78,
                reasoning=f"Decision failed due to error: {str(e)}. Defaulting to human assignment.",
                factors=[f"Error in decision process: {str(e)}"]
            )

    async def _create_suggestion(self, ticket_id: str, trace_id: str, 
                                classification: ClassificationResult, 
                                retrieval: RetrievalResult,
                                draft: DraftResult, 
                                decision: DecisionResult) -> Dict:
        """Create and save agent suggestion with comprehensive information"""
        try:
            suggestion = {
                'ticketId': ObjectId(ticket_id),
                'traceId': trace_id,
                'predictedCategory': classification.predicted_category,
                'articleIds': [ObjectId(aid) for aid in draft.citations if aid],
                'draftReply': draft.draft_reply,
                'confidence': decision.combined_confidence,
                'autoClosed': decision.auto_close,
                'modelInfo': {
                    'provider': self.llm_provider.get_provider_info()['provider'],
                    'model': self.llm_provider.get_provider_info()['model'],
                    'promptVersion': '2.0',
                    'latencyMs': classification.processing_time_ms + retrieval.processing_time_ms + draft.processing_time_ms,
                    'temperature': 0.1 if self.llm_provider.stub_mode else 0.7
                },
                'reasoning': {
                    'classificationReason': classification.reasoning,
                    'retrievalScore': retrieval.total_found,
                    'retrievalMethod': retrieval.search_method,
                    'confidenceFactors': decision.factors,
                    'draftReasoning': draft.reasoning,
                    'keywordScores': classification.keyword_scores
                },
                'createdAt': datetime.now(timezone.utc)
            }

            # Save suggestion to database
            result = await self.database.agentsuggestions.insert_one(suggestion)
            suggestion['_id'] = result.inserted_id

            # Update ticket with suggestion reference and new status
            await self.database.tickets.update_one(
                {'_id': ObjectId(ticket_id)},
                {
                    '$set': {
                        'agentSuggestionId': result.inserted_id,
                        'status': 'triaged',
                        'updatedAt': datetime.now(timezone.utc),
                        'predictedCategory': classification.predicted_category  # Store AI prediction
                    }
                }
            )

            return suggestion

        except Exception as e:
            logger.error(f"Failed to create suggestion: {e}")
            raise

    async def _auto_close_ticket(self, ticket_id: str, trace_id: str, suggestion: Dict):
        """Auto-close ticket with AI-generated reply"""
        try:
            # Create system reply
            reply = {
                'content': suggestion['draftReply'],
                'author': None,  # System-generated reply
                'authorType': 'system',
                'timestamp': datetime.now(timezone.utc),
                'isInternal': False,
                'metadata': {
                    'aiGenerated': True,
                    'confidence': suggestion['confidence'],
                    'traceId': trace_id
                }
            }

            # Update ticket status and add reply
            await self.database.tickets.update_one(
                {'_id': ObjectId(ticket_id)},
                {
                    '$set': {
                        'status': 'resolved',
                        'resolvedAt': datetime.now(timezone.utc),
                        'updatedAt': datetime.now(timezone.utc),
                        'resolvedBy': 'ai_system'
                    },
                    '$push': {'replies': reply}
                }
            )

            # Log the auto-close action
            await self._log_audit(ticket_id, trace_id, "system", "AUTO_CLOSED", {
                "confidence": suggestion['confidence'],
                "reply_length": len(suggestion['draftReply']),
                "articles_cited": len(suggestion['articleIds']),
                "predicted_category": suggestion['predictedCategory']
            })

        except Exception as e:
            logger.error(f"Failed to auto-close ticket {ticket_id}: {e}")
            raise

    async def _assign_to_human(self, ticket_id: str, trace_id: str):
        """Assign ticket to available human agent"""
        try:
            # Find available agents (simple round-robin, can be enhanced with load balancing)
            agents = await self.database.users.find({'role': 'agent'}).to_list(None)

            if agents:
                # Simple assignment to first available agent
                # TODO: Implement proper load balancing based on current workload
                assignee = agents[0]['_id']
                assignee_name = agents[0]['name']

                await self.database.tickets.update_one(
                    {'_id': ObjectId(ticket_id)},
                    {
                        '$set': {
                            'status': 'waiting_human',
                            'assignee': assignee,
                            'updatedAt': datetime.now(timezone.utc),
                            'assignedAt': datetime.now(timezone.utc)
                        }
                    }
                )

                await self._log_audit(ticket_id, trace_id, "system", "ASSIGNED_TO_HUMAN", {
                    "assignee_id": str(assignee),
                    "assignee_name": assignee_name,
                    "available_agents": len(agents)
                })

            else:
                # No agents available - mark as waiting
                await self.database.tickets.update_one(
                    {'_id': ObjectId(ticket_id)},
                    {
                        '$set': {
                            'status': 'waiting_human',
                            'updatedAt': datetime.now(timezone.utc)
                        }
                    }
                )

                await self._log_audit(ticket_id, trace_id, "system", "NO_AGENTS_AVAILABLE", {
                    "message": "No human agents available for assignment"
                })

        except Exception as e:
            logger.error(f"Failed to assign ticket {ticket_id} to human: {e}")
            raise

    async def _log_audit(self, ticket_id: str, trace_id: str, actor: str, action: str, meta: Dict):
        """Log audit event with comprehensive information"""
        try:
            audit_log = {
                'ticketId': ObjectId(ticket_id),
                'traceId': trace_id,
                'actor': actor,
                'actorId': None,  # System actions don't have a user ID
                'action': action,
                'meta': meta,
                'timestamp': datetime.now(timezone.utc)
            }

            await self.database.auditlogs.insert_one(audit_log)

        except Exception as e:
            # Don't fail the main workflow if audit logging fails
            logger.error(f"Failed to log audit event: {e}")
