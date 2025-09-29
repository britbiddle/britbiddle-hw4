# County Health Data API

A FastAPI-based REST API that provides access to county health rankings and zip code to county mapping data.

## Features

- **County Health Data**: Access to county health rankings with filtering by state, county, measure name, and year span
- **Zip Code Data**: Zip code to county mapping with filtering capabilities
- **Pagination**: Built-in pagination support for large datasets
- **CORS Support**: Cross-origin resource sharing enabled for web applications
- **Auto-generated Documentation**: Interactive API docs available at `/docs`

## API Endpoints

### Main Endpoints
- `GET /` - API information and available endpoints
- `GET /health` - Health check and database status
- `GET /docs` - Interactive API documentation

### County Health Data
- `GET /county_data` - Get county health data with optional filters
- `GET /county_data/states` - Get list of all states
- `GET /county_data/measures` - Get list of all health measures
- `GET /county_data/{fipscode}` - Get county data by FIPS code

### Zip Code Data
- `GET /zip_data` - Get zip code to county mapping data

## Query Parameters

### County Data Filters
- `state` - Filter by state name
- `county` - Filter by county name
- `measure_name` - Filter by health measure
- `year_span` - Filter by year span
- `limit` - Number of records to return (1-1000, default: 100)
- `offset` - Number of records to skip (default: 0)

### Zip Data Filters
- `zip_code` - Filter by zip code
- `state` - Filter by state abbreviation
- `county` - Filter by county name
- `city` - Filter by city name
- `limit` - Number of records to return (1-1000, default: 100)
- `offset` - Number of records to skip (default: 0)

## Example Usage

```bash
# Get county health data for California
curl "https://hw-4-liart.vercel.app/county_data?state=CA&limit=10"

# Get zip code data for New York
curl "https://hw-4-liart.vercel.app/zip_data?state=NY&limit=5"

# Get specific health measures
curl "https://hw-4-liart.vercel.app/county_data/measures"
```

## Local Development

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Run the development server:
```bash
python main.py
```

3. Access the API at `http://localhost:8000`

## Deployment to Vercel

1. Install Vercel CLI:
```bash
npm i -g vercel
```

2. Deploy:
```bash
vercel
```

3. Follow the prompts to configure your deployment

## Data Sources

- **County Health Rankings**: Comprehensive health data for US counties
- **Zip Code Database**: Mapping between zip codes and counties

## Database Files

- `county_health.db` - County health rankings data
- `data.db` - Zip code to county mapping data

Both databases are automatically included in the Vercel deployment.
