"""Non-mutating service checks. Supply a root URL as the first argument."""
import sys
import httpx

if __name__ == "__main__":
    base = sys.argv[1] if len(sys.argv)>1 else "http://localhost:8513"
    with httpx.Client(base_url=base, timeout=30) as client:
        assert client.get("/api/health").json()["ready"]
        assert client.get("/api/tasks").status_code == 401
        assert "board.js" in client.get("/").text
        assert client.get("/board.js").is_success
        print("Service, protected route and React bundle OK")
