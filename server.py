import sys
import os
import json

# Force UTF-8 output on Windows to prevent UnicodeEncodeError in server logs
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass

# Determine path of the public static folder
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PUBLIC_DIR = os.path.join(CURRENT_DIR, "public")

# ---------------------------------------------------------------------------
# Attempt FastAPI Setup
# ---------------------------------------------------------------------------
try:
    from fastapi import FastAPI, Query
    from fastapi.middleware.cors import CORSMiddleware
    from fastapi.responses import FileResponse, JSONResponse
    import uvicorn
    HAS_FASTAPI = True
except ImportError:
    HAS_FASTAPI = False

if HAS_FASTAPI:
    app = FastAPI(
        title="Fixed-Income Bond Analytics System",
        description="REST API for Horner's-Rule Bond Pricing & Analytics Engine",
        version="1.0.0"
    )

    # Enable CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── REST API Endpoints ──────────────────────────────────────────────────

    @app.get("/api/status")
    def api_status():
        """Retrieve backend system health status."""
        from fred_client import FRED_API_KEY
        return {
            "status": "online",
            "mode": "python-fastapi",
            "fred_api_configured": FRED_API_KEY is not None and len(FRED_API_KEY) > 0
        }

    @app.get("/api/gs10")
    def api_gs10(fallback: float = 0.045):
        """Fetch the latest GS10 10-Year Treasury Yield from FRED."""
        try:
            from fred_client import get_gs10_rate
            rate = get_gs10_rate(fallback=fallback)
            return {"status": "success", "rate": rate, "source": "fred"}
        except Exception as e:
            return JSONResponse(
                status_code=500,
                content={"status": "error", "rate": fallback, "message": str(e), "source": "fallback"}
            )

    @app.get("/api/price")
    def api_price(
        face_value: float = Query(1000.0, ge=0.01),
        coupon_rate: float = Query(0.05, ge=0.0, le=1.0),
        years_to_maturity: int = Query(10, ge=1),
        frequency: int = Query(2, ge=1),
        annual_yield: float = Query(0.04, ge=0.0001),
    ):
        """Price a bond via Horner's Rule and benchmark it vs the Naive power summation."""
        try:
            from normalizer import build_cash_flows
            from horner_engine import price_bond

            # Step 1: Normalise coupon payments using LCM and split rate
            cash_flows, r_period = build_cash_flows(
                face_value=face_value,
                annual_coupon_rate=coupon_rate,
                years_to_maturity=years_to_maturity,
                frequency=frequency,
                annual_yield=annual_yield,
            )

            # Step 2: Compute prices, duration, operation counts, and timing profiles
            result = price_bond(cash_flows, r_period)

            # Build present value breakdown for frontend charts
            pvs = [cf / (1 + r_period) ** t for t, cf in enumerate(cash_flows, 1)]
            discount_factors = [1 / (1 + r_period) ** t for t in range(1, len(cash_flows) + 1)]

            return {
                "status": "success",
                "price_horner": result.price_horner,
                "price_naive": result.price_naive,
                "macaulay_duration_periods": result.macaulay_duration,
                "macaulay_duration_years": result.macaulay_duration / frequency,
                "ops_horner": result.ops_horner,
                "ops_naive": result.ops_naive,
                "time_horner_us": result.time_horner_us,
                "time_naive_us": result.time_naive_us,
                "speedup": result.speedup(),
                "n_periods": result.n_periods,
                "r_period": result.r_period,
                "cash_flows": cash_flows,
                "pvs": pvs,
                "discount_factors": discount_factors,
            }
        except ValueError as val_err:
            return JSONResponse(
                status_code=400,
                content={"status": "error", "message": f"Validation Error: {str(val_err)}"}
            )
        except Exception as e:
            return JSONResponse(
                status_code=500,
                content={"status": "error", "message": f"Server Error: {str(e)}"}
            )

    # ── Serves static frontend files ────────────────────────────────────────

    @app.get("/")
    def get_index():
        index_path = os.path.join(PUBLIC_DIR, "index.html")
        if os.path.exists(index_path):
            return FileResponse(index_path)
        return {"status": "success", "message": "API online. Frontend 'public/index.html' not found."}

    @app.get("/{file_name}")
    def get_static_file(file_name: str):
        file_path = os.path.join(PUBLIC_DIR, file_name)
        if os.path.exists(file_path) and os.path.isfile(file_path):
            return FileResponse(file_path)
        return JSONResponse(status_code=404, content={"message": "File not found"})

# ---------------------------------------------------------------------------
# Fallback Web Server (Standard Library)
# ---------------------------------------------------------------------------
else:
    from http.server import SimpleHTTPRequestHandler, HTTPServer
    
    class ResilientStaticServer(SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            # Force the directory to point to our static assets folder
            super().__init__(*args, directory=PUBLIC_DIR, **kwargs)

        def end_headers(self):
            # Inject CORS headers on all files served in fallback mode
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            super().end_headers()

        def do_OPTIONS(self):
            self.send_response(200)
            self.end_headers()

        def do_GET(self):
            # Intercept API calls to support live FRED fetching or sandbox info
            if self.path.startswith("/api/status"):
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                status_info = {
                    "status": "sandboxed",
                    "mode": "python-fallback-http",
                    "message": "FastAPI is not installed. Web dashboard is utilizing browser-side engine fallback."
                }
                self.wfile.write(json.dumps(status_info).encode("utf-8"))
                return

            elif self.path.startswith("/api/gs10"):
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                
                # Fetch FRED yield dynamically if fred_client handles it
                try:
                    from fred_client import get_gs10_rate
                    rate = get_gs10_rate()
                    source = "fred"
                except Exception:
                    rate = 0.045
                    source = "fallback"
                
                self.wfile.write(json.dumps({"status": "success", "rate": rate, "source": source}).encode("utf-8"))
                return

            elif self.path.startswith("/api/price"):
                # Redirect price to a 501 / sandbox trigger response
                self.send_response(501)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({
                    "status": "error",
                    "message": "FastAPI is missing. Calculations will utilize browser-side fallback engine."
                }).encode("utf-8"))
                return

            # Default: Serve local static website files
            return super().do_GET()


# ---------------------------------------------------------------------------
# Runner Entry Point
# ---------------------------------------------------------------------------
def main():
    port = 8000
    host = "127.0.0.1"

    if HAS_FASTAPI:
        print("\n" + "=" * 60)
        print("🚀 STARTING FIXED-INCOME BOND ANALYTICS SERVER (FastAPI)")
        print(f"   Dashboard URL : http://{host}:{port}")
        print(f"   API Spec Docs : http://{host}:{port}/docs")
        print("=" * 60 + "\n")
        try:
            uvicorn.run("server:app", host=host, port=port, log_level="info", reload=False)
        except KeyboardInterrupt:
            print("\nShutting down server...")
    else:
        print("\n" + "=" * 60)
        print("⚠️  FASTAPI OR UVICORN IS NOT INSTALLED")
        print("   Running dynamic static fallback server instead.")
        print(f"   Dashboard URL : http://{host}:{port}")
        print("   -> Dashboard calculations will fall back to sandboxed JS engine.")
        print("   -> Live FRED GS10 yields will still be fetched via Python.")
        print("   To unlock high-precision timing, run: pip install -r requirements.txt")
        print("=" * 60 + "\n")
        try:
            with HTTPServer((host, port), ResilientStaticServer) as httpd:
                httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nShutting down server...")


if __name__ == "__main__":
    main()
