# County Health Data API

Vercel Link: https://britbiddle-hw4.vercel.app/

A FastAPI-based REST API that provides access to county health rankings data by ZIP code and health measure.

## Features

- **County Health Data**: POST endpoint to get county health data by ZIP code and measure name
- **Input Validation**: Validates 5-digit ZIP codes and specific health measures
- **Error Handling**: Proper HTTP status codes (400, 404, 418, 500)
- **CORS Support**: Cross-origin resource sharing enabled for web applications
- **Auto-generated Documentation**: Interactive API docs available at `/docs`

## API Endpoints

### Main Endpoints
- `GET /` - API information and available endpoints
- `GET /health` - Health check and database status
- `GET /docs` - Interactive API documentation

### County Health Data
- `POST /county_data` - Get county health data by ZIP code and measure name (main endpoint)
- `GET /county_data/states` - Get list of all states
- `GET /county_data/measures` - Get list of all valid health measures
- `GET /county_data/{fipscode}` - Get county data by FIPS code

### Zip Code Data
- `GET /zip_data` - Get zip code to county mapping data

## County Data Endpoint Usage

The main `/county_data` endpoint accepts POST requests with JSON data:

### Required Fields
- `zip` - 5-digit ZIP code (string)
- `measure_name` - One of the valid health measures (string)

### Optional Fields
- `coffee` - If set to "teapot", returns HTTP 418 "I'm a teapot"

### Valid Health Measures
- Violent crime rate
- Unemployment
- Children in poverty
- Diabetic screening
- Mammography screening
- Preventable hospital stays
- Uninsured
- Sexually transmitted infections
- Physical inactivity
- Adult obesity
- Premature Death
- Daily fine particulate matter

### Example Usage

```bash
# Get Adult obesity data for ZIP code 02138
curl -X POST "https://hw-4-liart.vercel.app/county_data" \
  -H "Content-Type: application/json" \
  -d '{"zip":"02138","measure_name":"Adult obesity"}'

# Test HTTP 418 error
curl -X POST "https://hw-4-liart.vercel.app/county_data" \
  -H "Content-Type: application/json" \
  -d '{"zip":"02138","measure_name":"Adult obesity","coffee":"teapot"}'

# Get valid measures list
curl "https://hw-4-liart.vercel.app/county_data/measures"
```

### Response Format

The API returns an array of health data records with the following schema:

```json
[
  {
    "confidence_interval_lower_bound": "0.22",
    "confidence_interval_upper_bound": "0.24",
    "county": "Middlesex County",
    "county_code": "17",
    "data_release_year": "2012",
    "denominator": "263078",
    "fipscode": "25017",
    "measure_id": "11",
    "measure_name": "Adult obesity",
    "numerator": "60771.02",
    "raw_value": "0.23",
    "state": "MA",
    "state_code": "25",
    "year_span": "2009"
  }
]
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
