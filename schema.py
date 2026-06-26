from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
from langchain_core.documents import Document

class TVSpecification(BaseModel):
    brand: str = Field(..., description="Brand name of the TV (e.g., Sony, Samsung)")
    screen_size_inches: Optional[float] = Field(None, description="Screen size in inches")
    resolution_type: Optional[str] = Field(None, description="Resolution (e.g., 4K, 8K, Full HD)")
    display_technology: Optional[str] = Field(None, description="Display panel type (e.g., OLED, QLED, LED)")
    refresh_rate_hz: Optional[float] = Field(None, description="Refresh rate in Hertz")

class TVProductModel(BaseModel):
    product_id: str = Field(..., alias="_id", description="Unique identifier for the product")
    title: str = Field(..., description="Full marketing title of the product")
    url: Optional[str] = Field(None, description="Product URL")
    image_url: Optional[str] = Field(None, description="Main product image URL")
    mrp_price_inr: Optional[float] = Field(None, description="Maximum Retail Price in INR")
    selling_price_inr: float = Field(0.0, description="Current buy button price in INR")
    coupon_discount: Optional[str] = Field(None, description="Coupon discount details")
    # Updated to allow None and default to 0.0 to fix validation errors
    rating: Optional[float] = Field(0.0, description="Average star rating (0.0 to 5.0)")
    specifications: TVSpecification = Field(..., description="Structured technical specs")
    special_features: List[str] = Field(default_factory=list, description="Key features bulleted on product page")

    model_config = ConfigDict(populate_by_name=True)

    def to_langchain_document(self) -> Document:
        page_content = (
            f"Title: {self.title}\n"
            f"Brand: {self.specifications.brand}\n"
            f"Technology: {self.specifications.display_technology} {self.specifications.resolution_type}\n"
            f"Features: {', '.join(self.special_features)}\n"
            f"Coupon: {self.coupon_discount}"
        )
        
        metadata = {
            "product_id": self.product_id,
            "title": self.title,
            "url": self.url or "",
            "image_url": self.image_url or "",
            "brand": self.specifications.brand,
            "mrp_price_inr": self.mrp_price_inr or 0.0,
            "selling_price_inr": self.selling_price_inr,
            "screen_size_inches": self.specifications.screen_size_inches or 0.0,
            "display_technology": self.specifications.display_technology or "Unknown",
            "refresh_rate_hz": self.specifications.refresh_rate_hz or 0.0,
            "rating": self.rating or 0.0
        }
        
        return Document(page_content=page_content, metadata=metadata)