import hashlib
import httpx
from backend.config import settings


class EasypaisaService:
    def __init__(self):
        self.store_id = settings.EASYPAISA_STORE_ID
        self.hash_key = settings.EASYPAISA_HASH_KEY
        self.base_url = "https://easypay.easypaisa.com.pk/tpg"

    async def initiate_payment(self, amount_pkr: float, order_id: str,
                               mobile: str) -> dict:
        payload = {
            "storeId": self.store_id,
            "amount": str(amount_pkr),
            "postBackURL": f"{settings.BASE_URL}/api/billing/easypaisa/callback",
            "orderRefNum": order_id,
            "transactionType": "MA",
            "mobileNum": mobile,
            "emailAddress": "",
        }
        hash_str = (
            f"{self.hash_key}amount={amount_pkr}"
            f"&orderRefNum={order_id}"
            f"&storeId={self.store_id}"
            f"&transactionType=MA"
        )
        payload["paymentToken"] = hashlib.sha256(hash_str.encode()).hexdigest()

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{self.base_url}/rest/initPayment",
                json=payload,
            )
            return response.json()


easypaisa_service = EasypaisaService()
