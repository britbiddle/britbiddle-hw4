from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
import sqlite3
import os
from typing import List, Optional, Dict, Any
import json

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
            "/county_data": "Get county health data with optional filters",
            "/zip_data": "Get zip code to county mapping data",
            "/county_data/states": "Get list of all states in health database",
            "/county_data/measures": "Get list of all health measures",
            "/county_data/{fipscode}": "Get county data by FIPS code",
            "/health": "Health check endpoint",
            "/docs": "API documentation"
        }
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

@app.get("/county_data")
async def get_county_data(
    state: Optional[str] = Query(None, description="Filter by state name"),
    county: Optional[str] = Query(None, description="Filter by county name"),
    measure_name: Optional[str] = Query(None, description="Filter by measure name"),
    year_span: Optional[str] = Query(None, description="Filter by year span"),
    limit: int = Query(100, ge=1, le=1000, description="Number of records to return"),
    offset: int = Query(0, ge=0, description="Number of records to skip")
):
    """
    Get county health data with optional filters.
    
    Returns county health ranking data with support for filtering by:
    - State name
    - County name  
    - Measure name
    - Year span
    
    Supports pagination with limit and offset parameters.
    """
    try:
        conn = get_db_connection("health")
        conn.row_factory = dict_factory
        cursor = conn.cursor()
        
        # Build the query with filters
        query = "SELECT * FROM data WHERE 1=1"
        params = []
        
        if state:
            query += " AND State LIKE ?"
            params.append(f"%{state}%")
            
        if county:
            query += " AND County LIKE ?"
            params.append(f"%{county}%")
            
        if measure_name:
            query += " AND Measure_name LIKE ?"
            params.append(f"%{measure_name}%")
            
        if year_span:
            query += " AND Year_span LIKE ?"
            params.append(f"%{year_span}%")
        
        # Add ordering and pagination
        query += " ORDER BY State, County, Year_span LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        
        cursor.execute(query, params)
        results = cursor.fetchall()
        
        # Get total count for pagination info
        count_query = "SELECT COUNT(*) FROM data WHERE 1=1"
        count_params = []
        
        if state:
            count_query += " AND State LIKE ?"
            count_params.append(f"%{state}%")
            
        if county:
            count_query += " AND County LIKE ?"
            count_params.append(f"%{county}%")
            
        if measure_name:
            count_query += " AND Measure_name LIKE ?"
            count_params.append(f"%{measure_name}%")
            
        if year_span:
            count_query += " AND Year_span LIKE ?"
            count_params.append(f"%{year_span}%")
        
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
                "state": state,
                "county": county,
                "measure_name": measure_name,
                "year_span": year_span
            }
        }
        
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
    """Get list of all unique measure names in the health database"""
    try:
        conn = get_db_connection("health")
        conn.row_factory = dict_factory
        cursor = conn.cursor()
        
        cursor.execute("SELECT DISTINCT Measure_name FROM data ORDER BY Measure_name")
        measures = cursor.fetchall()
        
        conn.close()
        
        return {"measures": [measure["Measure_name"] for measure in measures]}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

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
