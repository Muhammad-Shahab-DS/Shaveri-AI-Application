import hashlib
import hmac
from datetime import datetime
import httpx
from backend.config import settings


class JazzCashService:
    def __init__(self):
        self.merchant_id = settings.JAZZCASH_MERCHANT_ID
        self.password = settings.JAZZCASH_PASSWORD
        self.integrity_salt = settings.JAZZCASH_INTEGRITY_SALT
        self.base_url = "https://payments.jazzcash.com.pk/ApplicationAPI/API"

    def generate_hash(self, params: dict) -> str:
        sorted_values = "&".join(str(v) for _, v in sorted(params.items()))
        hash_str = f"{self.integrity_salt}&{sorted_values}"
        return hmac.new(
            self.integrity_salt.encode(),
            hash_str.encode(),
            hashlib.sha256,
        ).hexdigest().upper()

    async def initiate_payment(self, amount_pkr: int, order_id: str,
                               customer_mobile: str) -> dict:
        now = datetime.now()
        params = {
            "pp_MerchantID": self.merchant_id,
            "pp_Password": self.password,
            "pp_TxnCurrency": "PKR",
            "pp_Amount": str(amount_pkr * 100),
            "pp_TxnRefNo": order_id,
            "pp_MobileNumber": customer_mobile,
            "pp_TxnType": "MWALLET",
            "pp_TxnDateTime": now.strftime("%Y%m%d%H%M%S"),
            "pp_TxnExpiryDateTime": now.strftime("%Y%m%d%H%M%S"),
            "pp_ReturnURL": f"{settings.BASE_URL}/api/billing/jazzcash/callback",
        }
        params["pp_SecureHash"] = self.generate_hash(params)

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{self.base_url}/2.0/Purchase/DoMWalletTransaction",
                json=params,
            )
            return response.json()


jazzcash_service = JazzCashService()
