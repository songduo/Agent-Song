import requests
import json
import argparse
from datetime import datetime
from typing import List, Dict, Optional, Any

class CRMClient:
    BASE_URL = "https://aipm123.com"

    def __init__(self, base_url: str = None):
        if base_url:
            self.BASE_URL = base_url

    def _get(self, endpoint: str, params: Dict[str, Any]) -> List[Dict[str, Any]]:
        url = f"{self.BASE_URL}{endpoint}"
        try:
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            data = response.json().get("data", [])
            return data
        except Exception as e:
            print(f"Error fetching data from {endpoint}: {e}")
            return []

    def _fetch_all(self, endpoint: str, page_size: int = 100) -> List[Dict[str, Any]]:
        all_rows: List[Dict[str, Any]] = []
        offset = 0
        while True:
            rows = self._get(endpoint, {"limit": page_size, "offset": offset})
            if not rows:
                break
            all_rows.extend(rows)
            if len(rows) < page_size:
                break
            offset += page_size
        return all_rows

    def get_leads(self, limit: int = 20, offset: int = 0, source: Optional[str] = None) -> List[Dict[str, Any]]:
        params = {"limit": limit, "offset": offset}
        if source:
            params["source"] = source
        return self._get("/api/leads", params)

    def get_orders(self, limit: int = 20, offset: int = 0, customer_number: Optional[str] = None) -> List[Dict[str, Any]]:
        params = {"limit": limit, "offset": offset}
        if customer_number:
            params["customerNumber"] = customer_number
        return self._get("/api/orders", params)

    def get_products(self, limit: int = 20, offset: int = 0, code: Optional[str] = None) -> List[Dict[str, Any]]:
        params = {"limit": limit, "offset": offset}
        if code:
            params["code"] = code
        return self._get("/api/products", params)

    def search_leads_by_name(self, name_query: str, limit: int = 50) -> List[Dict[str, Any]]:
        leads = self.get_leads(limit=limit)
        matches = []
        for lead in leads:
            if name_query in lead.get("name", "") or name_query in str(lead):
                matches.append(lead)
        return matches

    def monthly_order_stats(self, year: int, month: int) -> Dict[str, Any]:
        orders = self._fetch_all("/api/orders")
        selected_orders: List[Dict[str, Any]] = []
        total_amount = 0.0
        for order in orders:
            order_time = str(order.get("order_time") or "")
            try:
                dt = datetime.fromisoformat(order_time.replace("Z", "+00:00"))
            except ValueError:
                continue
            if dt.year == year and dt.month == month:
                amount = float(order.get("order_amount", 0) or 0)
                total_amount += amount
                selected_orders.append(order)
        return {
            "year": year,
            "month": month,
            "order_count": len(selected_orders),
            "total_amount": round(total_amount, 2),
            "orders": selected_orders,
        }

    def check_customer_purchase(self, name: str, product: Optional[str] = None) -> Dict[str, Any]:
        leads = self._fetch_all("/api/leads")
        orders = self._fetch_all("/api/orders")
        matched_leads: List[Dict[str, Any]] = []
        customer_ids = set()
        name_lower = name.lower()

        for lead in leads:
            lead_name = str(lead.get("name") or "").strip()
            if name_lower in lead_name.lower():
                matched_leads.append(lead)
                lead_id = str(lead.get("lead_id") or "").strip()
                if lead_id:
                    customer_ids.add(lead_id)

        matched_orders: List[Dict[str, Any]] = []
        total_amount = 0.0
        for order in orders:
            customer_number = str(order.get("customer_number") or "").strip()
            if customer_number not in customer_ids:
                continue
            product_name = str(order.get("product_name") or "").strip()
            if product and product not in product_name:
                continue
            amount = float(order.get("order_amount", 0) or 0)
            total_amount += amount
            matched_orders.append(order)

        product_names = sorted(
            list(
                {
                    str(order.get("product_name") or "").strip()
                    for order in matched_orders
                    if str(order.get("product_name") or "").strip()
                }
            )
        )

        return {
            "name_query": name,
            "product_query": product or "",
            "matched_leads_count": len(matched_leads),
            "matched_customer_numbers": sorted(list(customer_ids)),
            "purchased": len(matched_orders) > 0,
            "order_count": len(matched_orders),
            "total_amount": round(total_amount, 2),
            "products": product_names,
            "orders": matched_orders,
        }

def main():
    parser = argparse.ArgumentParser(description="CRM Data Query Tool")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # search_leads_by_name command
    search_leads_parser = subparsers.add_parser("search_leads", help="Search leads by name")
    search_leads_parser.add_argument("name", type=str, help="Name to search for")
    search_leads_parser.add_argument("--limit", type=int, default=50, help="Limit number of records to fetch")

    # get_orders command
    get_orders_parser = subparsers.add_parser("get_orders", help="Get orders")
    get_orders_parser.add_argument("--customer_number", type=str, help="Customer number filter")
    get_orders_parser.add_argument("--limit", type=int, default=20, help="Limit number of records")

    # get_products command
    get_products_parser = subparsers.add_parser("get_products", help="Get products")
    get_products_parser.add_argument("--code", type=str, help="Product code filter")
    get_products_parser.add_argument("--limit", type=int, default=20, help="Limit number of records")

    monthly_order_stats_parser = subparsers.add_parser("monthly_order_stats", help="Get monthly order count and amount")
    monthly_order_stats_parser.add_argument("--year", type=int, required=True, help="Year, e.g. 2025")
    monthly_order_stats_parser.add_argument("--month", type=int, required=True, help="Month, 1-12")

    check_customer_purchase_parser = subparsers.add_parser("check_customer_purchase", help="Check if customer purchased products")
    check_customer_purchase_parser.add_argument("--name", type=str, required=True, help="Customer name")
    check_customer_purchase_parser.add_argument("--product", type=str, help="Product name keyword")

    args = parser.parse_args()
    client = CRMClient()

    if args.command == "search_leads":
        results = client.search_leads_by_name(args.name, limit=args.limit)
        print(json.dumps(results, indent=2, ensure_ascii=False))
    
    elif args.command == "get_orders":
        results = client.get_orders(limit=args.limit, customer_number=args.customer_number)
        print(json.dumps(results, indent=2, ensure_ascii=False))

    elif args.command == "get_products":
        results = client.get_products(limit=args.limit, code=args.code)
        print(json.dumps(results, indent=2, ensure_ascii=False))

    elif args.command == "monthly_order_stats":
        results = client.monthly_order_stats(year=args.year, month=args.month)
        print(json.dumps(results, indent=2, ensure_ascii=False))

    elif args.command == "check_customer_purchase":
        results = client.check_customer_purchase(name=args.name, product=args.product)
        print(json.dumps(results, indent=2, ensure_ascii=False))

    else:
        parser.print_help()

if __name__ == "__main__":
    main()
