from backend.tasks.celery_app import celery_app
from backend.tasks.scraping_tasks import get_sync_db
from bson import ObjectId


@celery_app.task
def send_low_credit_warning(tenant_id: str):
    """Send email when credits are low."""
    db = get_sync_db()
    tenant = db.tenants.find_one({"_id": ObjectId(tenant_id)})
    if not tenant:
        return

    balance = tenant.get("credits", {}).get("balance", 0)
    if balance >= 500:
        return

    from backend.services.email_service import EmailService
    import asyncio

    html = f"""
    <html>
    <body>
        <h2>Low Credit Warning</h2>
        <p>Your Shaveri AI credit balance is low: <strong>{balance} credits</strong></p>
        <p>Recharge now to keep your AI agents running.</p>
    </body>
    </html>
    """

    asyncio.run(EmailService.send_email(
        tenant["email"],
        "Low Credit Warning - Shaveri AI",
        html,
    ))


@celery_app.task
def send_subscription_expiry_reminder(tenant_id: str):
    """Remind tenant about upcoming subscription expiry."""
    db = get_sync_db()
    tenant = db.tenants.find_one({"_id": ObjectId(tenant_id)})
    if not tenant:
        return

    from backend.services.email_service import EmailService
    import asyncio

    plan_name = tenant.get("subscription", {}).get("plan_name", "")
    html = f"""
    <html>
    <body>
        <h2>Subscription Expiring Soon</h2>
        <p>Your {plan_name} plan is expiring soon.</p>
        <p>Renew now to continue using Shaveri AI services.</p>
    </body>
    </html>
    """

    asyncio.run(EmailService.send_email(
        tenant["email"],
        "Subscription Expiring - Shaveri AI",
        html,
    ))
