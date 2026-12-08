"""
DeepQShield - Backend Server Entrypoint
Starts Uvicorn ASGI server on http://127.0.0.1:8000
"""

import uvicorn
import os
import sys
import argparse

# Ensure project root is in sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="DeepQShield Backend Server")
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", 8001)), help="Port to run backend on (default: 8001)")
    parser.add_argument("--host", type=str, default=os.environ.get("HOST", "127.0.0.1"), help="Host to bind (default: 127.0.0.1)")
    args = parser.parse_args()

    port = args.port
    host = args.host

    print("==========================================================================")
    print("  DEEPQSHIELD AI FORENSICS & POST-QUANTUM CRYPTOGRAPHIC EVIDENCE PLATFORM")
    print("==========================================================================")
    print(f"  API Service starting on: http://{host}:{port}")
    print(f"  API Documentation:       http://{host}:{port}/docs")
    print("==========================================================================")
    uvicorn.run(
        "backend.app.main:app",
        host=host,
        port=port,
        reload=False,
        log_level="info"
    )
