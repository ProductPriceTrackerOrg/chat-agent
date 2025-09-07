import httpx
import asyncio
import os
from typing import Optional, Dict, Any
from dotenv import load_dotenv

load_dotenv()

# Use environment variable for the Base URL to make it configurable
BASE_URL = os.getenv("MAIN_API_BASE_URL", "http://localhost:9000")

async def get_product_data(product_id: int) -> Optional[Dict[Any, Any]]:
    """
    Fetches the product details JSON from your API endpoint.
    
    Args:
        product_id (int): The ID of the product to fetch
        
    Returns:
        Optional[Dict]: Product data as JSON or None if error occurs
    """
    url = f"{BASE_URL}/api/v1/products/{product_id}"
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            print(f"Error fetching product {product_id}: {e.response.status_code}")
            return None
        except Exception as e:
            print(f"An unexpected error occurred: {e}")
            return None

def format_data_for_llm(product_json: Dict[Any, Any]) -> str:
    """
    Converts the product JSON into a clean, readable text block for the LLM.
    
    Args:
        product_json (Dict): The product data in JSON format
        
    Returns:
        str: Formatted product information as a string
    """
    if not product_json or "product" not in product_json:
        return "Product information is not available."
    
    product = product_json["product"]
    
    # Start building the text block
    context_parts = [
        f"Product Name: {product.get('name', 'N/A')}",
        f"Brand: {product.get('brand', 'N/A')}",
        f"Category: {product.get('category', 'N/A')}",
        f"Description: {product.get('description', 'No description available.')}",
        "\nAvailable Variants:"
    ]
    
    # Loop through variants and format them
    variants = product.get("variants", [])
    if not variants:
        context_parts.append("- No variants listed.")
    else:
        for variant in variants:
            price_str = f"LKR {variant.get('price', 0):,.2f}"
            availability = "In Stock" if variant.get('is_available') else "Out of Stock"
            variant_line = f"- Title: {variant.get('title', 'N/A')}, Price: {price_str} ({availability})"
            context_parts.append(variant_line)
            
    return "\n".join(context_parts)