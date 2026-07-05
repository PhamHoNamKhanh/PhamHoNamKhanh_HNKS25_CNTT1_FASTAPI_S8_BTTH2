

import re
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()

assets = [
    {"id": 1, "serial_number": "SN-MAC-01", "model": "MacBook Pro M3", "stock_available": 5, "status": "READY"},
    {"id": 2, "serial_number": "SN-DELL-02", "model": "Dell UltraSharp 27", "stock_available": 10, "status": "READY"},
    {"id": 3, "serial_number": "SN-THINK-03", "model": "ThinkPad X1 Carbon", "stock_available": 0, "status": "REPAIRING"},
]

allocations = [
    {
        "id": 1,
        "asset_id": 1,
        "employee_email": "dev.nguyen@company.com",
        "allocated_quantity": 1,
        "start_date": "2026-07-01",
        "duration_months": 12,
    }
]

next_asset_id = 4
next_allocation_id = 2

VALID_STATUS = ["READY", "ALLOCATED", "REPAIRING", "SCRAPPED"]

class AssetInput(BaseModel):
    serial_number: str
    model: str
    stock_available: int
    status: str


class AllocationInput(BaseModel):
    asset_id: int
    employee_email: str
    allocated_quantity: int
    start_date: str
    duration_months: int

@app.post("/assets")
def create_asset(item: AssetInput):
    global next_asset_id


    for a in assets:
        if a["serial_number"] == item.serial_number:
            raise HTTPException(status_code=400, detail="serial_number đã tồn tại")


    if len(item.model) < 2 or len(item.model) > 255:
        raise HTTPException(status_code=400, detail="model phải từ 2 đến 255 ký tự")

 
    if item.stock_available < 0:
        raise HTTPException(status_code=400, detail="stock_available phải >= 0")

    if item.status not in VALID_STATUS:
        raise HTTPException(status_code=400, detail=f"status phải là một trong {VALID_STATUS}")

    new_asset = {
        "id": next_asset_id,
        "serial_number": item.serial_number,
        "model": item.model,
        "stock_available": item.stock_available,
        "status": item.status,
    }
    assets.append(new_asset)
    next_asset_id += 1
    return new_asset


@app.get("/assets")
def get_assets(keyword: str = None, status: str = None, min_stock: int = None):
    result = assets

    if keyword:
        result = [
            a for a in result
            if keyword.lower() in a["serial_number"].lower() or keyword.lower() in a["model"].lower()
        ]

    if status:
        result = [a for a in result if a["status"] == status]

    if min_stock is not None:
        result = [a for a in result if a["stock_available"] >= min_stock]

    return result
@app.get("/assets/{asset_id}")
def get_asset(asset_id: int):
    for a in assets:
        if a["id"] == asset_id:
            return a
    raise HTTPException(status_code=404, detail="Asset not found")


@app.put("/assets/{asset_id}")
def update_asset(asset_id: int, item: AssetInput):
    target = None
    for a in assets:
        if a["id"] == asset_id:
            target = a
            break

    if target is None:
        raise HTTPException(status_code=404, detail="Asset not found")
    for a in assets:
        if a["serial_number"] == item.serial_number and a["id"] != asset_id:
            raise HTTPException(status_code=400, detail="serial_number đã tồn tại")

    if len(item.model) < 2 or len(item.model) > 255:
        raise HTTPException(status_code=400, detail="model phải từ 2 đến 255 ký tự")

    if item.stock_available < 0:
        raise HTTPException(status_code=400, detail="stock_available phải >= 0")

    if item.status not in VALID_STATUS:
        raise HTTPException(status_code=400, detail=f"status phải là một trong {VALID_STATUS}")

    target["serial_number"] = item.serial_number
    target["model"] = item.model
    target["stock_available"] = item.stock_available
    target["status"] = item.status
    return target

@app.delete("/assets/{asset_id}")
def delete_asset(asset_id: int):
    for a in assets:
        if a["id"] == asset_id:
            assets.remove(a)
            return {"message": "Đã xóa thành công"}
    raise HTTPException(status_code=404, detail="Asset not found")


@app.post("/allocations")
def create_allocation(item: AllocationInput):
    global next_allocation_id
    asset = None
    for a in assets:
        if a["id"] == item.asset_id:
            asset = a
            break

    if asset is None:
        raise HTTPException(status_code=404, detail="Asset not found")


    if asset["status"] != "READY":
        raise HTTPException(status_code=400, detail="Thiết bị không ở trạng thái READY")

    if item.allocated_quantity <= 0:
        raise HTTPException(status_code=400, detail="allocated_quantity phải lớn hơn 0")

    if item.allocated_quantity > asset["stock_available"]:
        raise HTTPException(status_code=400, detail="allocated_quantity vượt quá số lượng tồn kho")