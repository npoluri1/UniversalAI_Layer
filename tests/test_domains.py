import sys
import os
import time
import json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.business import BillingEngine, SubscriptionTier, SubscriptionPlan, Invoice, PaymentProcessor, AnalyticsEngine, EnterpriseManager, WhiteLabelEngine
from src.business.billing import AuditTrail, UsageRecord
from src.business.enterprise import SLAContract, Workspace, Team
from src.business.analytics import UsageReport, CostAnalysis, ROICalculator
from src.functional import (
    TranslationMemory, WorkflowEngine, QualityEstimator, ContentModerator,
    NotificationEngine, FileProcessor, BatchEngine,
)
from src.functional.translation_memory import TMEntry, FuzzyMatcher, TermDatabase
from src.functional.workflow import ReviewTask, ReviewStage, ApprovalChain, Pipeline
from src.functional.quality import QualityScore, ConfidenceScorer, HumanReviewQueue
from src.functional.moderation import ProfanityFilter, PIIMasker, ModerationResult
from src.functional.notifications import EmailNotifier, WebhookNotifier, SlackNotifier, TeamsNotifier, PagerDutyNotifier
from src.functional.file_processor import FileFormat, ParsedDocument, SubtitleParser, DocumentParser
from src.functional.batch import TranslationJob, JobStatus, JobQueue, TranslationItem
from src.technical import (
    MetricsCollector, StructuredLogger, HealthProbe, DistributedCache, CacheLayer, CachePolicy,
    MessageBroker, MessageQueue, EventBus, SolaceClient, RabbitMQClient, KafkaClient,
    CircuitBreaker, RetryPolicy, RateLimiter, Bulkhead, ResiliencePipeline, APIGateway,
    WebhookManager, APIVersionRouter, APIEndpoint,
)
from src.technical.caching import CacheStats
from src.technical.messaging import Message, MessagePriority
from src.technical.resilience import CircuitState
from src.technical.observability import TracingContext
from src.orchestrator.supervisor import DomainManager
import unittest


class TestBusinessDomain(unittest.TestCase):
    def setUp(self):
        self.billing = BillingEngine()

    def test_subscription_tier_values(self):
        self.assertEqual(SubscriptionTier.FREE.value, "free")
        self.assertEqual(SubscriptionTier.PROFESSIONAL.value, "professional")

    def test_default_plans(self):
        plans = SubscriptionPlan.default_plans()
        self.assertEqual(plans[SubscriptionTier.FREE].price_monthly_usd, 0)
        self.assertEqual(plans[SubscriptionTier.PROFESSIONAL].price_monthly_usd, 99)
        self.assertEqual(plans[SubscriptionTier.ENTERPRISE].max_users, 100)
        self.assertEqual(plans[SubscriptionTier.ULTIMATE].max_translations_per_day, 1000000)

    def test_subscribe(self):
        result = self.billing.subscribe("user1", SubscriptionTier.PROFESSIONAL)
        self.assertEqual(result["tier"], "professional")
        self.assertIn("invoice_id", result)
        self.assertEqual(self.billing.get_user_tier("user1"), SubscriptionTier.PROFESSIONAL)

    def test_subscribe_annual(self):
        result = self.billing.subscribe("user2", SubscriptionTier.STARTER, annual=True)
        self.assertEqual(result["tier"], "starter")
        self.assertGreater(result["price"], 0)

    def test_free_tier(self):
        self.assertEqual(self.billing.get_user_tier("unknown"), SubscriptionTier.FREE)

    def test_track_usage(self):
        self.billing.subscribe("user3", SubscriptionTier.PROFESSIONAL)
        result = self.billing.track_usage("user3", translations=50, api_calls=10)
        self.assertFalse(result["over_limit"])

    def test_track_usage_over_limit(self):
        self.billing.subscribe("user4", SubscriptionTier.FREE)
        result = self.billing.track_usage("user4", translations=200)
        self.assertTrue(result["over_limit"])

    def test_generate_invoice(self):
        self.billing.subscribe("user5", SubscriptionTier.STARTER)
        invoice = self.billing.generate_invoice("user5")
        self.assertIsNotNone(invoice)
        self.assertEqual(invoice.status, "pending")

    def test_generate_invoice_free(self):
        self.assertIsNone(self.billing.generate_invoice("free_user"))

    def test_process_payment(self):
        self.billing.subscribe("user6", SubscriptionTier.STARTER)
        invoice = self.billing.generate_invoice("user6")
        tx = self.billing.process_payment(invoice.invoice_id, method="card")
        self.assertTrue(tx["success"])

    def test_payment_processor(self):
        pp = PaymentProcessor()
        tx = pp.charge("user7", 99.99)
        attempts = 0
        while not tx["success"] and attempts < 5:
            tx = pp.charge("user7", 99.99)
            attempts += 1
        self.assertTrue(tx["success"])
        refund = pp.refund(tx["transaction_id"])
        self.assertTrue(refund["refunded"])

    def test_invoice_mark_paid(self):
        inv = Invoice(user_id="u1", tier=SubscriptionTier.PROFESSIONAL, amount_usd=99)
        inv.mark_paid("paypal")
        self.assertEqual(inv.status, "paid")
        self.assertIsNotNone(inv.paid_at)
        self.assertEqual(inv.payment_method, "paypal")

    def test_invoice_summary(self):
        inv = Invoice(user_id="u1", tier=SubscriptionTier.ULTIMATE, amount_usd=1999)
        s = inv.summary()
        self.assertEqual(s["amount"], "$1999.00")
        self.assertEqual(s["status"], "pending")

    def test_billing_get_status(self):
        self.billing.subscribe("u1", SubscriptionTier.PROFESSIONAL)
        self.billing.subscribe("u2", SubscriptionTier.ENTERPRISE)
        status = self.billing.get_status()
        self.assertEqual(status["active_subscriptions"], 2)

    def test_usage_record_over_limit(self):
        rec = UsageRecord(user_id="test", tier=SubscriptionTier.FREE, translations_count=500, storage_gb=10)
        plan = SubscriptionPlan.default_plans()[SubscriptionTier.FREE]
        violations = rec.is_over_limit(plan)
        self.assertTrue(len(violations) > 0)

    def test_usage_record_no_violations(self):
        rec = UsageRecord(user_id="test", tier=SubscriptionTier.ENTERPRISE, translations_count=50)
        plan = SubscriptionPlan.default_plans()[SubscriptionTier.ENTERPRISE]
        violations = rec.is_over_limit(plan)
        self.assertEqual(len(violations), 0)

    def test_enterprise_create_workspace(self):
        em = EnterpriseManager()
        ws = em.create_workspace("Acme Corp", "owner1")
        self.assertEqual(ws.name, "Acme Corp")
        self.assertIn("owner1", ws.members)

    def test_enterprise_add_member(self):
        em = EnterpriseManager()
        ws = em.create_workspace("TestCorp", "owner")
        result = em.add_member(ws.workspace_id, "user2")
        self.assertTrue(result)
        self.assertIn("user2", ws.members)

    def test_enterprise_create_team(self):
        em = EnterpriseManager()
        ws = em.create_workspace("Corp", "owner")
        team = em.create_team("Engineers", ws.workspace_id)
        self.assertEqual(team.name, "Engineers")

    def test_enterprise_get_workspace(self):
        em = EnterpriseManager()
        ws = em.create_workspace("Test", "owner")
        self.assertIsNotNone(em.get_workspace(ws.workspace_id))
        self.assertIsNone(em.get_workspace("nonexistent"))

    def test_enterprise_get_status(self):
        em = EnterpriseManager()
        em.create_workspace("W1", "o1")
        em.create_workspace("W2", "o2")
        status = em.get_status()
        self.assertEqual(status["workspaces"], 2)

    def test_sla_create_contract(self):
        em = EnterpriseManager()
        contract = em.sla.create_contract("user1", uptime=99.99, latency_ms=200)
        self.assertEqual(contract.uptime_guarantee_pct, 99.99)
        self.assertEqual(contract.max_latency_ms, 200)

    def test_sla_violation(self):
        em = EnterpriseManager()
        em.sla.create_contract("user1", latency_ms=100)
        em.sla.record_latency("user1", 5000)
        status = em.sla.get_status("user1")
        self.assertEqual(status["status"], "breached")
        self.assertGreater(status["violations"], 0)

    def test_sla_get_status_no_contract(self):
        em = EnterpriseManager()
        status = em.sla.get_status("unknown")
        self.assertEqual(status["status"], "no_contract")

    def test_team_operations(self):
        team = Team(name="Devs")
        team.add_member("alice", role="lead")
        team.add_member("bob")
        self.assertIn("alice", team.members)
        self.assertEqual(team.roles["alice"], "lead")
        team.remove_member("bob")
        self.assertNotIn("bob", team.members)

    def test_analytics_generate_report(self):
        ae = AnalyticsEngine()
        report = ae.generate_report([{"text": "hello"}], period_days=7)
        self.assertEqual(report.total_translations, 1)

    def test_analytics_cost_analysis(self):
        ae = AnalyticsEngine()
        cost = ae.cost_analysis(api_calls=10000, audio_minutes=60, storage_gb=5, compute_hours=10)
        self.assertEqual(cost["total"], round(10000*0.0001 + 60*0.005 + 5*0.10 + 10*0.50, 4))

    def test_analytics_roi(self):
        ae = AnalyticsEngine()
        roi = ae.roi_analysis(100000)
        self.assertGreater(roi["time_saved_hours"], 0)

    def test_cost_analysis_detailed(self):
        ca = CostAnalysis()
        result = ca.estimate(api_calls=1000)
        self.assertAlmostEqual(result["api_calls"], 0.10)

    def test_roi_calculator(self):
        r = ROICalculator()
        result = r.calculate(50000)
        self.assertIn("roi_multiplier", result)
        self.assertIn("efficiency_gain_pct", result)

    def test_whitelabel_create_brand(self):
        wl = WhiteLabelEngine()
        brand = wl.create_brand("MyCompany", primary_color="#ff0000")
        self.assertEqual(brand.company_name, "MyCompany")
        self.assertEqual(brand.primary_color, "#ff0000")

    def test_whitelabel_configure_domain(self):
        wl = WhiteLabelEngine()
        brand = wl.create_brand("Test")
        cd = wl.configure_domain(brand.brand_id, "translate.mycompany.com")
        self.assertIsNotNone(cd)
        self.assertEqual(cd.domain, "translate.mycompany.com")

    def test_whitelabel_verify_domain(self):
        wl = WhiteLabelEngine()
        brand = wl.create_brand("Test")
        wl.configure_domain(brand.brand_id, "test.com")
        result = wl.verify_domain(brand.brand_id)
        self.assertTrue(result)

    def test_whitelabel_apply_theme(self):
        wl = WhiteLabelEngine()
        brand = wl.create_brand("Test", primary_color="#00ff00")
        html = "<style>:root{--primary:{{PRIMARY_COLOR}};}</style>"
        result = wl.apply_theme(brand.brand_id, html)
        self.assertIn("#00ff00", result)

    def test_whitelabel_get_status(self):
        wl = WhiteLabelEngine()
        wl.create_brand("A")
        wl.create_brand("B")
        status = wl.get_status()
        self.assertEqual(status["brands"], 2)

    def test_audit_trail_log(self):
        audit = AuditTrail()
        audit.log("user1", "translate", "translation:123", {"lang": "en-es"}, "192.168.1.1")
        audit.log("user1", "login", "session:456")
        results = audit.query(user_id="user1")
        self.assertEqual(len(results), 2)

    def test_audit_trail_filter(self):
        audit = AuditTrail()
        audit.log("u1", "translate", "t:1")
        audit.log("u1", "login", "s:1")
        audit.log("u2", "translate", "t:2")
        results = audit.query(action="translate")
        self.assertEqual(len(results), 2)

    def test_audit_trail_export(self):
        audit = AuditTrail()
        audit.log("u1", "action", "res")
        export = audit.export()
        self.assertEqual(len(export), 1)


class TestFunctionalDomain(unittest.TestCase):
    def test_translation_memory_add(self):
        tm = TranslationMemory()
        entry = tm.add("Hello", "Hola", "en", "es", domain="general", user="test")
        self.assertEqual(entry.source_text, "Hello")
        self.assertEqual(entry.target_text, "Hola")

    def test_translation_memory_find_exact(self):
        tm = TranslationMemory()
        tm.add("Good morning", "Buenos días", "en", "es")
        found = tm.find_exact("Good morning", "en", "es")
        self.assertIsNotNone(found)
        self.assertEqual(found.target_text, "Buenos días")

    def test_translation_memory_fuzzy_lookup(self):
        tm = TranslationMemory()
        tm.add("Hello world", "Hola mundo", "en", "es")
        result = tm.suggest_translation("Hello world!", "en", "es")
        self.assertEqual(result, "Hola mundo")

    def test_translation_memory_no_match(self):
        tm = TranslationMemory()
        result = tm.suggest_translation("Something completely different", "en", "fr")
        self.assertIsNone(result)

    def test_translation_memory_stats(self):
        tm = TranslationMemory()
        tm.add("A", "X", "en", "es")
        tm.add("B", "Y", "en", "fr")
        stats = tm.get_stats()
        self.assertEqual(stats["entries"], 2)
        self.assertEqual(stats["languages"] >= 2, True)

    def test_fuzzy_matcher(self):
        fm = FuzzyMatcher(0.6)
        entries = [TMEntry(source_text="Hello world", target_text="Hola mundo")]
        best = fm.find_best("Hello", entries)
        self.assertIsNotNone(best)

    def test_term_database(self):
        td = TermDatabase()
        td.add_term("API", "Interfaz de Programación", "en-es")
        result = td.lookup("API", "en-es")
        self.assertEqual(result, "Interfaz de Programación")

    def test_term_database_apply(self):
        td = TermDatabase()
        td.add_term("SDK", "kit de desarrollo", "en-es")
        result = td.apply_all("Use the SDK to build apps", "en-es")
        self.assertIn("kit de desarrollo", result)

    def test_workflow_create_chain(self):
        wf = WorkflowEngine()
        chain = wf.create_chain("Review Chain", [{"stage_name": "QA", "reviewers": ["alice"], "min_approvals": 1}])
        self.assertEqual(len(chain.stages), 1)

    def test_workflow_review_task_auto_approved(self):
        wf = WorkflowEngine()
        task = wf.create_review_task("t1", "Hello", "Hola", "en-es", 0.96)
        self.assertEqual(task.stage, ReviewStage.AUTO_REVIEWED)

    def test_workflow_review_task_pending(self):
        wf = WorkflowEngine()
        task = wf.create_review_task("t2", "Hello", "Hola", "en-es", 0.85)
        self.assertEqual(task.stage, ReviewStage.PENDING_HUMAN)

    def test_workflow_get_pending_tasks(self):
        wf = WorkflowEngine()
        wf.create_review_task("t1", "A", "B", "en-es", 0.85)
        wf.create_review_task("t2", "C", "D", "en-es", 0.95)
        pending = wf.get_pending_tasks()
        self.assertEqual(len(pending), 1)

    def test_workflow_approve_review(self):
        task = ReviewTask(translation_id="t1", source_text="Hi", translated_text="Hola", lang_pair="en-es")
        task.approve("reviewer1", "Looks good")
        self.assertEqual(task.stage, ReviewStage.APPROVED)
        self.assertEqual(task.reviewer, "reviewer1")

    def test_workflow_reject_review(self):
        task = ReviewTask(translation_id="t1")
        task.reject("reviewer1", "Incorrect")
        self.assertEqual(task.stage, ReviewStage.REJECTED)

    def test_pipeline_advance(self):
        pipe = Pipeline(["detect", "translate", "output"])
        result = pipe.advance("detect", {"lang": "en"})
        self.assertEqual(result["stage"], "detect")
        self.assertEqual(result["index"], 1)
        pipe.advance("translate", {"text": "hola"})
        pipe.advance("output", {"done": True})
        self.assertTrue(pipe.results["output"]["done"])

    def test_quality_estimate(self):
        qe = QualityEstimator()
        score = qe.estimate("Hello world", "Hola mundo", 0.95)
        self.assertGreater(score.overall, 0.8)
        self.assertLessEqual(score.overall, 1.0)

    def test_quality_flag_for_review(self):
        qe = QualityEstimator()
        score = QualityScore(overall=0.5)
        flagged = qe.flag_for_review("t1", "Hello", "Hola", score)
        self.assertTrue(flagged)
        self.assertEqual(qe.review_queue.get_queue_size(), 1)

    def test_quality_no_flag(self):
        qe = QualityEstimator()
        score = QualityScore(overall=0.95)
        flagged = qe.flag_for_review("t1", "Hello", "Hola", score)
        self.assertFalse(flagged)

    def test_confidence_scorer(self):
        cs = ConfidenceScorer()
        score = cs.score(10, 12, 0.95)
        self.assertAlmostEqual(score.overall, 0.95 * max(0, 1 - abs(1 - 12/20) * 0.1))

    def test_human_review_queue(self):
        hq = HumanReviewQueue()
        hq.enqueue("t1", "Hello", "Hola", 0.75)
        hq.submit_review("t1", True, "reviewer1", feedback="Good")
        self.assertEqual(hq.get_queue_size(), 0)
        self.assertEqual(len(hq.reviews), 1)

    def test_content_moderator_profanity(self):
        cm = ContentModerator()
        result = cm.moderate("This is a badword here", mask_pii=False)
        self.assertFalse(result.passed)
        self.assertIn("badword", result.profanity_found)

    def test_content_moderator_clean(self):
        cm = ContentModerator()
        result = cm.moderate("This is a clean message", mask_pii=False)
        self.assertTrue(result.passed)

    def test_content_moderator_pii(self):
        cm = ContentModerator()
        result = cm.moderate("My email is test@example.com and phone is +65-1234-5678", mask_profanity=False)
        self.assertFalse(result.passed)
        self.assertGreater(len(result.pii_found), 0)
        self.assertIn("[REDACTED_EMAIL]", result.masked_text)

    def test_content_moderator_sensitive_topics(self):
        cm = ContentModerator()
        result = cm.moderate("This involves violence and drugs", mask_pii=False, mask_profanity=False)
        self.assertFalse(result.passed)
        self.assertIn("violence", result.sensitive_topics)

    def test_profanity_filter(self):
        pf = ProfanityFilter()
        self.assertTrue(pf.contains_profanity("This is a badword"))
        self.assertFalse(pf.contains_profanity("This is clean"))
        masked = pf.mask("This is a badword")
        self.assertEqual(masked, "This is a ***")

    def test_pii_masker(self):
        masker = PIIMasker()
        masked, found = masker.mask("Email: user@test.com, NRIC: S1234567A")
        self.assertIn("[REDACTED_EMAIL]", masked)
        self.assertIn("[REDACTED_NRIC]", masked)

    def test_notification_email(self):
        n = NotificationEngine()
        notif = n.email.send("test@example.com", "Hello", "Body")
        self.assertEqual(notif.status, "sent")
        self.assertEqual(notif.channel, "email")

    def test_notification_email_invalid(self):
        n = NotificationEngine()
        notif = n.email.send("invalid", "Hello", "Body")
        self.assertEqual(notif.status, "failed")

    def test_notification_webhook(self):
        n = NotificationEngine()
        n.webhook.register("https://hooks.example.com/translate")
        results = n.webhook.send("translate.completed", {"text": "hello"})
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].status, "sent")

    def test_notification_slack(self):
        n = NotificationEngine()
        notif = n.slack.send("#general", "Test message")
        self.assertEqual(notif.status, "failed")

    def test_notification_teams(self):
        n = NotificationEngine()
        notif = n.teams.send("Alert", "Something happened")
        self.assertEqual(notif.status, "failed")

    def test_notification_pagerduty(self):
        n = NotificationEngine()
        notif = n.pagerduty.trigger("System down", severity="critical")
        self.assertEqual(notif.status, "failed")

    def test_notification_notify_all(self):
        n = NotificationEngine()
        results = n.notify_all("Test subject", "Test body", channels=["email"])
        self.assertGreater(len(results), 0)

    def test_file_processor_detect_srt(self):
        fp = FileProcessor()
        fmt = fp.detect_format("1\n00:00:01,000 --> 00:00:02,000\nHello\n")
        self.assertEqual(fmt, FileFormat.SRT)

    def test_file_processor_detect_vtt(self):
        fp = FileProcessor()
        fmt = fp.detect_format("WEBVTT\n\n00:00:01.000 --> 00:00:02.000\nHello")
        self.assertEqual(fmt, FileFormat.VTT)

    def test_file_processor_detect_txt(self):
        fp = FileProcessor()
        fmt = fp.detect_format("Just plain text")
        self.assertEqual(fmt, FileFormat.TXT)

    def test_subtitle_parser_srt(self):
        sp = SubtitleParser()
        doc = sp.parse_srt("1\n00:00:01,000 --> 00:00:02,500\nHello world\n\n2\n00:00:03,000 --> 00:00:04,000\nGoodbye")
        self.assertEqual(doc.segment_count(), 2)
        self.assertEqual(doc.segments[0]["text"], "Hello world")

    def test_subtitle_parser_vtt(self):
        sp = SubtitleParser()
        doc = sp.parse_vtt("WEBVTT\n\n00:00:01.000 --> 00:00:02.000\nHello VTT")
        self.assertEqual(doc.segment_count(), 1)

    def test_subtitle_to_srt(self):
        sp = SubtitleParser()
        srt = sp.to_srt([{"start": "00:00:01,000", "end": "00:00:02,000", "text": "Hello"}])
        self.assertIn("Hello", srt)
        self.assertIn("00:00:01,000", srt)

    def test_document_parser_json(self):
        dp = DocumentParser()
        doc = dp.parse('{"text": "Hello JSON"}', FileFormat.JSON)
        self.assertEqual(doc.segment_count(), 1)

    def test_document_parser_csv(self):
        dp = DocumentParser()
        doc = dp.parse("line1\nline2\nline3", FileFormat.CSV)
        self.assertEqual(doc.segment_count(), 3)

    def test_batch_create_job(self):
        be = BatchEngine()
        items = [{"text": "Hello", "source_lang": "en", "target_lang": "es"}]
        job = be.create_job("Test Batch", items)
        self.assertEqual(job.name, "Test Batch")
        self.assertEqual(job.total_items, 1)
        self.assertEqual(job.status, JobStatus.QUEUED)

    def test_batch_process(self):
        be = BatchEngine()
        be.create_job("Batch1", [{"text": "Hello", "source_lang": "en", "target_lang": "es"}])
        processed = be.process_all()
        self.assertEqual(len(processed), 1)
        self.assertEqual(processed[0].status, JobStatus.COMPLETED)

    def test_batch_job_progress(self):
        job = TranslationJob(name="Test")
        job.add_item("Hello", "en", "es")
        job.add_item("World", "en", "fr")
        job.update_progress()
        self.assertAlmostEqual(job.progress, 0.0)
        job.items[0].status = JobStatus.COMPLETED
        job.update_progress()
        self.assertAlmostEqual(job.progress, 50.0)

    def test_job_queue_operations(self):
        q = JobQueue()
        job1 = TranslationJob(name="J1")
        job2 = TranslationJob(name="J2")
        q.enqueue(job1)
        q.enqueue(job2)
        self.assertEqual(q.get_status()["total"], 2)
        dequeued = q.dequeue()
        self.assertEqual(dequeued.name, "J1")
        self.assertEqual(dequeued.status, JobStatus.PROCESSING)

    def test_job_queue_cancel(self):
        q = JobQueue()
        job = TranslationJob(name="CancelMe")
        q.enqueue(job)
        result = q.cancel(job.job_id)
        self.assertTrue(result)
        self.assertEqual(job.status, JobStatus.CANCELLED)


class TestTechnicalDomain(unittest.TestCase):
    def test_metrics_collector(self):
        mc = MetricsCollector()
        mc.increment("requests")
        mc.increment("requests", 5)
        mc.gauge("connections", 42)
        mc.observe("latency", 0.5)
        mc.time("translate_ms", 150.0)
        snap = mc.snapshot()
        self.assertEqual(snap["counters"]["requests"], 6)
        self.assertEqual(snap["gauges"]["connections"], 42)

    def test_structured_logger(self):
        sl = StructuredLogger()
        sl.info("Test message", trace_id="abc123")
        sl.warn("Warning", component="test")
        sl.error("Error occurred", error_code=500)

    def test_health_probe(self):
        hp = HealthProbe(service_name="test-svc")
        self.assertEqual(hp.status, "healthy")
        hp.check("database", True)
        hp.check("cache", False, "Connection refused")
        self.assertEqual(hp.status, "degraded")
        self.assertFalse(hp.is_healthy())

    def test_health_report(self):
        hp = HealthProbe()
        hp.check("db", True)
        report = hp.report()
        self.assertEqual(report["service"], "universal-ai")
        self.assertIn("uptime_seconds", report)

    def test_tracing_context(self):
        tc = TracingContext()
        tc.new_span()
        self.assertIsNotNone(tc.span_id)
        self.assertNotEqual(tc.trace_id, "")

    def test_cache_layer_set_get(self):
        cl = CacheLayer(name="test", max_size=10, ttl_seconds=60)
        cl.set("key1", "value1")
        self.assertEqual(cl.get("key1"), "value1")

    def test_cache_layer_miss(self):
        cl = CacheLayer(name="test")
        self.assertIsNone(cl.get("nonexistent"))

    def test_cache_layer_delete(self):
        cl = CacheLayer(name="test")
        cl.set("key", "val")
        cl.delete("key")
        self.assertIsNone(cl.get("key"))

    def test_cache_layer_eviction(self):
        cl = CacheLayer(name="tiny", max_size=2, ttl_seconds=60)
        cl.set("a", "1")
        cl.set("b", "2")
        cl.set("c", "3")
        self.assertIsNone(cl.get("a"))

    def test_cache_layer_ttl_expiry(self):
        cl = CacheLayer(name="ttl", max_size=10, ttl_seconds=0)
        cl.set("key", "val")
        time.sleep(0.01)
        self.assertIsNone(cl.get("key"))

    def test_cache_stats(self):
        cl = CacheLayer(name="stats", max_size=5)
        cl.get("miss")
        cl.set("k", "v")
        cl.get("k")
        stats = cl.get_status()
        self.assertGreater(stats["misses"], 0)
        self.assertGreater(stats["hits"], 0)

    def test_distributed_cache(self):
        dc = DistributedCache()
        dc.add_layer("layer1", max_size=100, ttl=300)
        dc.set("key", "value", layer="layer1")
        self.assertEqual(dc.get("key", layer="layer1"), "value")

    def test_message_broker(self):
        mb = MessageBroker()
        mb.publish("test.topic", {"hello": "world"})
        status = mb.get_status()
        self.assertIn("queue", status)

    def test_message_queue(self):
        mq = MessageQueue("test")
        msg = Message(topic="test", payload={"data": 1})
        mq.publish("events", msg)
        msgs = mq.consume("events")
        self.assertEqual(len(msgs), 1)
        self.assertEqual(mq.queue_depth("events"), 0)

    def test_message_priority(self):
        self.assertEqual(MessagePriority.LOW.value, 0)
        self.assertEqual(MessagePriority.CRITICAL.value, 3)

    def test_solace_client(self):
        sc = SolaceClient(host="solace.lta.gov.sg", vpn="lta-erp2")
        self.assertTrue(sc.connect())
        sc.publish("lta/erp2/rates", {"zone": "CBD"})
        status = sc.get_status()
        self.assertTrue(status["connected"])

    def test_rabbitmq_client(self):
        rq = RabbitMQClient(host="mq1.lta.gov.sg", queue="translations")
        self.assertTrue(rq.connect())
        rq.publish("translations", {"text": "hello"})
        msgs = rq.consume("translations")
        self.assertEqual(len(msgs), 1)

    def test_kafka_client(self):
        kc = KafkaClient(bootstrap_servers="kafka-cluster:9092")
        self.assertTrue(kc.connect())
        kc.produce("translations", key="en-es", value={"text": "hello"})
        msgs = kc.consume("translations")
        self.assertEqual(len(msgs), 1)

    def test_event_bus(self):
        eb = EventBus()
        received = []
        def handler(msg): received.append(msg)
        eb.subscribe("translation.completed", handler)
        eb.publish("translation.completed", {"text": "hello"}, source="test")
        self.assertEqual(len(received), 1)

    def test_circuit_breaker_closed(self):
        cb = CircuitBreaker(name="test", failure_threshold=3)
        self.assertEqual(cb.state, CircuitState.CLOSED)

    def test_circuit_breaker_opens(self):
        cb = CircuitBreaker(name="test", failure_threshold=2)
        for _ in range(2):
            try:
                cb.call(lambda: (_ for _ in ()).throw(Exception("fail")))
            except Exception:
                pass
        self.assertEqual(cb.state, CircuitState.OPEN)

    def test_circuit_breaker_reset(self):
        cb = CircuitBreaker(name="test", failure_threshold=1)
        try:
            cb.call(lambda: (_ for _ in ()).throw(Exception("fail")))
        except Exception:
            pass
        cb.reset()
        self.assertEqual(cb.state, CircuitState.CLOSED)

    def test_retry_policy(self):
        rp = RetryPolicy(max_retries=2, base_delay=0.01)
        calls = []
        def fail_twice():
            calls.append(1)
            if len(calls) < 3:
                raise ValueError("not yet")
            return "success"
        result = rp.execute(fail_twice)
        self.assertEqual(result, "success")
        self.assertEqual(len(calls), 3)

    def test_rate_limiter(self):
        rl = RateLimiter(max_calls=5, window_seconds=60)
        for _ in range(5):
            self.assertTrue(rl.acquire())
        self.assertFalse(rl.acquire())

    def test_rate_limiter_remaining(self):
        rl = RateLimiter(max_calls=10, window_seconds=60)
        for _ in range(3):
            rl.acquire()
        self.assertEqual(rl.remaining(), 7)

    def test_bulkhead(self):
        bh = Bulkhead(max_concurrent=5)
        def work(): return "done"
        result = bh.execute(work)
        self.assertEqual(result, "done")

    def test_bulkhead_reject(self):
        bh = Bulkhead(max_concurrent=0, max_queue=0)
        with self.assertRaises(Exception):
            bh.execute(lambda: "never")

    def test_resilience_pipeline(self):
        rp = ResiliencePipeline("test")
        result = rp.execute(lambda x: x + 1, 5)
        self.assertEqual(result, 6)

    def test_api_gateway_handle(self):
        gw = APIGateway()
        def handler(body): return {"translated": "hola"}
        ep = APIEndpoint(path="/translate", method="POST", version="v1", handler=handler)
        gw.router.register("v1", ep)
        result = gw.handle_request("/translate", "POST", body={"text": "hello"})
        self.assertEqual(result["status"], 200)
        self.assertEqual(result["data"]["translated"], "hola")

    def test_api_gateway_not_found(self):
        gw = APIGateway()
        result = gw.handle_request("/unknown", "GET")
        self.assertEqual(result["status"], 404)

    def test_api_version_router(self):
        r = APIVersionRouter()
        r.register("v2", APIEndpoint(path="/translate", method="POST", version="v2"))
        ep = r.resolve("/translate", "POST", "v2")
        self.assertIsNotNone(ep)

    def test_webhook_manager(self):
        wm = WebhookManager()
        wm.register("https://hooks.example.com/evt", events=["translate.completed"])
        results = wm.dispatch("translate.completed", {"text": "hello"})
        self.assertEqual(len(results), 1)
        self.assertTrue(results[0]["success"])

    def test_webhook_sign_payload(self):
        wh = WebhookManager()
        reg = wh.register("https://example.com/hook", events=["test"], secret="mysecret")
        sig = reg.sign_payload('{"hello":"world"}')
        self.assertIsInstance(sig, str)
        self.assertGreater(len(sig), 0)

    def test_plugin_registry(self):
        gw = APIGateway()
        gw.plugins.register("sentiment", {"name": "sentiment"}, version="1.0", description="Sentiment analysis")
        plugins = gw.plugins.list()
        self.assertEqual(len(plugins), 1)
        self.assertIsNotNone(gw.plugins.get("sentiment"))

    def test_domain_manager(self):
        dm = DomainManager()
        status = dm.get_full_status()
        self.assertIn("billing", status)
        self.assertIn("tm", status)
        self.assertIn("cache", status)
        self.assertIn("metrics", status)

    def test_domain_manager_billing_integration(self):
        dm = DomainManager()
        dm.billing.subscribe("enterprise_client", SubscriptionTier.ENTERPRISE)
        self.assertEqual(dm.billing.get_user_tier("enterprise_client"), SubscriptionTier.ENTERPRISE)

    def test_domain_manager_cross_domain(self):
        dm = DomainManager()
        text = "Contact me at user@example.com"
        result = dm.moderation.moderate(text)
        self.assertFalse(result.passed)
        self.assertIn("[REDACTED_EMAIL]", result.masked_text)

    def test_domain_manager_translation_workflow(self):
        dm = DomainManager()
        dm.tm.add("Hello", "Hola", "en", "es")
        suggestion = dm.tm.suggest_translation("Hello", "en", "es")
        self.assertEqual(suggestion, "Hola")


if __name__ == "__main__":
    unittest.main()
