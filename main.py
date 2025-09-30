from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator
import sqlite3
import os
from typing import List, Optional, Dict, Any
import json
import re

# Valid measure names
VALID_MEASURES = [
    "Violent crime rate",
    "Unemployment", 
    "Children in poverty",
    "Diabetic screening",
    "Mammography screening",
    "Preventable hospital stays",
    "Uninsured",
    "Sexually transmitted infections",
    "Physical inactivity",
    "Adult obesity",
    "Premature Death",
    "Daily fine particulate matter"
]

class CountyDataRequest(BaseModel):
    zip: str = Field(..., description="5-digit ZIP code")
    measure_name: str = Field(..., description="Health measure name")
    coffee: Optional[str] = Field(None, description="Optional coffee parameter")
    
    @field_validator('zip')
    @classmethod
    def validate_zip(cls, v):
        if not re.match(r'^\d{5}$', v):
            raise ValueError('ZIP code must be exactly 5 digits')
        return v
    
    @field_validator('measure_name')
    @classmethod
    def validate_measure_name(cls, v):
        if v not in VALID_MEASURES:
            raise ValueError(f'measure_name must be one of: {", ".join(VALID_MEASURES)}')
        return v

app = FastAPI(
    title="County Health Data API",
    description="API for accessing county health rankings and zip code data",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Database paths
ZIP_DB_PATH = os.path.join(os.path.dirname(__file__), "data.db")
HEALTH_DB_PATH = os.path.join(os.path.dirname(__file__), "county_health.db")

def get_db_connection(db_type="zip"):
    """Get database connection"""
    if db_type == "zip":
        db_path = ZIP_DB_PATH
    elif db_type == "health":
        db_path = HEALTH_DB_PATH
    else:
        raise HTTPException(status_code=400, detail="Invalid database type")
    
    if not os.path.exists(db_path):
        raise HTTPException(status_code=500, detail=f"Database not found: {db_path}")
    return sqlite3.connect(db_path)

def dict_factory(cursor, row):
    """Convert sqlite3.Row to dict"""
    d = {}
    for idx, col in enumerate(cursor.description):
        d[col[0]] = row[idx]
    return d

@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "message": "County Health Data API",
        "version": "1.0.0",
        "endpoints": {
            "/county_data": "POST endpoint - Get county health data by ZIP code and measure name",
            "/zip_data": "Get zip code to county mapping data",
            "/county_data/states": "Get list of all states in health database",
            "/county_data/measures": "Get list of all health measures",
            "/county_data/{fipscode}": "Get county data by FIPS code",
            "/health": "Health check endpoint",
            "/docs": "API documentation"
        },
        "valid_measures": VALID_MEASURES
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        # Check zip database
        zip_conn = get_db_connection("zip")
        zip_cursor = zip_conn.cursor()
        zip_cursor.execute("SELECT COUNT(*) FROM data")
        zip_count = zip_cursor.fetchone()[0]
        zip_conn.close()
        
        # Check health database
        health_conn = get_db_connection("health")
        health_cursor = health_conn.cursor()
        health_cursor.execute("SELECT COUNT(*) FROM data")
        health_count = health_cursor.fetchone()[0]
        health_conn.close()
        
        return {
            "status": "healthy", 
            "databases": {
                "zip_county": zip_count,
                "county_health": health_count
            }
        }
    except Exception as e:
        return {"status": "unhealthy", "error": str(e)}

@app.post("/county_data")
async def get_county_data(request: CountyDataRequest):
    """
    Get county health data by ZIP code and measure name.
    
    Accepts JSON POST data with:
    - zip: 5-digit ZIP code (required)
    - measure_name: Health measure name (required)
    - coffee: Optional parameter (if "teapot", returns HTTP 418)
    
    Returns county health ranking data for the specified ZIP code and measure.
    """
    try:
        # Check for coffee=teapot first (HTTP 418)
        if request.coffee == "teapot":
            raise HTTPException(status_code=418, detail="I'm a teapot")
        
        # Validate required fields (Pydantic already handles this, but being explicit)
        if not request.zip or not request.measure_name:
            raise HTTPException(status_code=400, detail="Both 'zip' and 'measure_name' are required")
        
        # Get county information from ZIP code
        zip_conn = get_db_connection("zip")
        zip_conn.row_factory = dict_factory
        zip_cursor = zip_conn.cursor()
        
        # Find county for the ZIP code
        zip_cursor.execute("SELECT county, state_abbreviation FROM data WHERE zip = ? LIMIT 1", (request.zip,))
        zip_result = zip_cursor.fetchone()
        zip_conn.close()
        
        if not zip_result:
            raise HTTPException(status_code=404, detail=f"No data found for ZIP code: {request.zip}")
        
        county_name = zip_result["county"]
        state_abbrev = zip_result["state_abbreviation"]
        
        # Get health data for the county and measure
        health_conn = get_db_connection("health")
        health_conn.row_factory = dict_factory
        health_cursor = health_conn.cursor()
        
        # Query health data with proper SQL parameterization
        health_cursor.execute(
            "SELECT * FROM data WHERE County = ? AND Measure_name = ? ORDER BY Year_span",
            (county_name, request.measure_name)
        )
        health_results = health_cursor.fetchall()
        health_conn.close()
        
        if not health_results:
            raise HTTPException(status_code=404, detail=f"No data found for ZIP code {request.zip} and measure '{request.measure_name}'")
        
        # Convert results to the expected schema format
        formatted_results = []
        for row in health_results:
            formatted_row = {
                "confidence_interval_lower_bound": row.get("Confidence_Interval_Lower_Bound", ""),
                "confidence_interval_upper_bound": row.get("Confidence_Interval_Upper_Bound", ""),
                "county": row.get("County", ""),
                "county_code": row.get("County_code", ""),
                "data_release_year": row.get("Data_Release_Year", ""),
                "denominator": row.get("Denominator", ""),
                "fipscode": row.get("fipscode", ""),
                "measure_id": row.get("Measure_id", ""),
                "measure_name": row.get("Measure_name", ""),
                "numerator": row.get("Numerator", ""),
                "raw_value": row.get("Raw_value", ""),
                "state": row.get("State", ""),
                "state_code": row.get("State_code", ""),
                "year_span": row.get("Year_span", "")
            }
            formatted_results.append(formatted_row)
        
        return formatted_results
        
    except HTTPException:
        # Re-raise HTTP exceptions as-is
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

@app.get("/zip_data")
async def get_zip_data(
    zip_code: Optional[str] = Query(None, description="Filter by zip code"),
    state: Optional[str] = Query(None, description="Filter by state abbreviation"),
    county: Optional[str] = Query(None, description="Filter by county name"),
    city: Optional[str] = Query(None, description="Filter by city name"),
    limit: int = Query(100, ge=1, le=1000, description="Number of records to return"),
    offset: int = Query(0, ge=0, description="Number of records to skip")
):
    """
    Get zip code to county mapping data with optional filters.
    
    Returns zip code data with support for filtering by:
    - Zip code
    - State abbreviation
    - County name
    - City name
    
    Supports pagination with limit and offset parameters.
    """
    try:
        conn = get_db_connection("zip")
        conn.row_factory = dict_factory
        cursor = conn.cursor()
        
        # Build the query with filters
        query = "SELECT * FROM data WHERE 1=1"
        params = []
        
        if zip_code:
            query += " AND \"_zip\" LIKE ?"
            params.append(f"%{zip_code}%")
            
        if state:
            query += " AND state_abbreviation LIKE ?"
            params.append(f"%{state}%")
            
        if county:
            query += " AND county LIKE ?"
            params.append(f"%{county}%")
            
        if city:
            query += " AND default_city LIKE ?"
            params.append(f"%{city}%")
        
        # Add ordering and pagination
        query += " ORDER BY \"_zip\", state_abbreviation LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        
        cursor.execute(query, params)
        results = cursor.fetchall()
        
        # Get total count for pagination info
        count_query = "SELECT COUNT(*) FROM data WHERE 1=1"
        count_params = []
        
        if zip_code:
            count_query += " AND \"_zip\" LIKE ?"
            count_params.append(f"%{zip_code}%")
            
        if state:
            count_query += " AND state_abbreviation LIKE ?"
            count_params.append(f"%{state}%")
            
        if county:
            count_query += " AND county LIKE ?"
            count_params.append(f"%{county}%")
            
        if city:
            count_query += " AND default_city LIKE ?"
            count_params.append(f"%{city}%")
        
        cursor.execute(count_query, count_params)
        total_count = cursor.fetchone()["COUNT(*)"]
        
        conn.close()
        
        return {
            "data": results,
            "pagination": {
                "total": total_count,
                "limit": limit,
                "offset": offset,
                "has_more": offset + limit < total_count
            },
            "filters_applied": {
                "zip_code": zip_code,
                "state": state,
                "county": county,
                "city": city
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

@app.get("/county_data/states")
async def get_states():
    """Get list of all unique states in the health database"""
    try:
        conn = get_db_connection("health")
        conn.row_factory = dict_factory
        cursor = conn.cursor()
        
        cursor.execute("SELECT DISTINCT State FROM data WHERE State != 'US' ORDER BY State")
        states = cursor.fetchall()
        
        conn.close()
        
        return {"states": [state["State"] for state in states]}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

@app.get("/county_data/measures")
async def get_measures():
    """Get list of all valid measure names"""
    return {"measures": VALID_MEASURES}

@app.get("/county_data/{fipscode}")
async def get_county_by_fips(fipscode: str):
    """Get county data by FIPS code from health database"""
    try:
        conn = get_db_connection("health")
        conn.row_factory = dict_factory
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM data WHERE fipscode = ? LIMIT 50", (fipscode,))
        results = cursor.fetchall()
        
        conn.close()
        
        if not results:
            raise HTTPException(status_code=404, detail=f"No data found for FIPS code: {fipscode}")
        
        return {"data": results}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
