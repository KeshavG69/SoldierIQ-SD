from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv(".env", override=True)


class Settings(BaseSettings):
    # Application
    APP_NAME: str = "SoldierIQ Backend"
    ENVIRONMENT: str = "development"
    DEBUG: bool = False

    # Database
    MONGODB_URL: str = ""
    MONGODB_DATABASE: str = "soldieriq"



    # LLM APIs
    OPENAI_API_KEY: str = ""
    OPENROUTER_API_KEY: str = ""
    # Chat mic-button dictation model (OpenRouter STT). Deepgram Nova-3 is what
    # Claude Code's own dictation uses.
    VOICE_STT_MODEL: str = "deepgram/nova-3"
    GROQ_API_KEY: str = ""
    ELEVENLABS_API_KEY: str = ""
    FUNCTION_API_KEY: str = ""

    # Exa web search (agno ExaTools) for the chat agent. Empty = web search off.
    EXA_API_KEY: str = ""

    # OSINT tools (backend/osint). Every key is optional: a tool whose key is
    # missing is hidden from the agent; keyless tools always work.
    # search_osint_tools ranks tools with Jev (OpenRouter decision model); "none" = keyword ranking only.
    OSINT_TOOL_SEARCH_MODEL: str = "typesafe/jev-1.14"
    OSINT_TOOL_SEARCH_TIMEOUT_S: float = 4.0
    FIRMS_MAP_KEY: str = ""            # NASA FIRMS active fires / thermal anomalies
    AISSTREAM_API_KEY: str = ""        # aisstream.io live AIS ship positions
    UCDP_API_TOKEN: str = ""           # UCDP GED conflict events (x-ucdp-access-token)
    ACLED_USERNAME: str = ""           # ACLED account email
    ACLED_PASSWORD: str = ""           # ACLED account password (OAuth token grant)
    WINDY_API_KEY: str = ""            # Windy public webcams
    EIA_API_KEY: str = ""              # US Energy Information Administration
    ABUSECH_AUTH_KEY: str = ""         # abuse.ch URLhaus / ThreatFox
    CLOUDFLARE_RADAR_TOKEN: str = ""   # Cloudflare Radar internet outages (optional; IODA is keyless)
    COPERNICUS_CLIENT_ID: str = ""     # Copernicus Data Space (Sentinel-5P NO2)
    COPERNICUS_CLIENT_SECRET: str = ""
    GOOGLE_FACTCHECK_API_KEY: str = "" # Google Fact Check Tools (optional, for verify_claim)
    REDDIT_CLIENT_ID: str = ""         # Reddit app (script/installed), official OAuth API
    REDDIT_CLIENT_SECRET: str = ""

    # ── E2B document sandbox (utils/e2b_sandbox.py, utils/document_tool.py) ──
    # build_document runs docgen in an E2B microVM, one per chat session.
    E2B_API_KEY: str = ""
    # Template built from backend/e2b.Dockerfile (docgen + LibreOffice baked in).
    # Empty = E2B's stock code-interpreter, which lacks the document libraries.
    E2B_TEMPLATE_ID: str = ""
    E2B_SANDBOX_TIMEOUT_S: int = 1800
    E2B_PAUSE_GRACE_S: int = 30
    E2B_SANDBOX_MAX_IDLE_DAYS: int = 7
    E2B_ALLOW_INTERNET: bool = False
    # How long a built document's download link stays valid (iDrive E2 presign max is 7 days).
    CHAT_DOCUMENT_URL_TTL_S: int = 7 * 24 * 3600


    # iDrive E2 Storage
    IDRIVEE2_ENDPOINT_URL: str = ""
    IDRIVEE2_ACCESS_KEY_ID: str = ""
    IDRIVEE2_SECRET_ACCESS_KEY: str = ""
    IDRIVEE2_BUCKET_NAME: str = ""

    # Document Processing
    UNSTRUCTURED_API_KEY: str = ""
    UNSTRUCTURED_API_URL: str = ""
    # For image-based / scanned PDFs (no text layer), parse with Unstructured's
    # native VLM strategy: a vision model reads the rendered pages. Provider must
    # be one Unstructured supports (openai | anthropic | google | bedrock |
    # vertexai | azure_openai); model is that provider's vision model id.
    VLM_MODEL_PROVIDER: str = "openai"
    VLM_MODEL: str = "gpt-4o-mini"  # smaller/cheaper vision model; gpt-4o for higher fidelity

    # Video Processing
    VIDEO_TARGET_FPS: int = 4  # Frame extraction rate (frames per second)
    VIDEO_SSIM_THRESHOLD: float = 0.6  # Scene detection sensitivity (0-1)
    VIDEO_MIN_CLIP_DURATION: float = 10.0  # Minimum scene length in seconds
    VIDEO_MAX_CLIP_DURATION: float = 45.0  # Maximum scene length in seconds

    # File Storage
    PRESIGNED_URL_EXPIRATION: int = 604800  # 7 days in seconds (maximum)

    # Redis Configuration (for Celery)
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: str = ""

    # Celery Configuration
    CELERY_BROKER_URL: str = ""  # Will be set from REDIS_HOST/PORT
    CELERY_RESULT_BACKEND: str = ""  # Will be set from REDIS_HOST/PORT

    # Keycloak Authentication
    KEYCLOAK_SERVER_URL: str = "http://localhost:8080"
    KEYCLOAK_REALM: str = "SoldierIQ"
    KEYCLOAK_CLIENT_ID: str = "soldieriq-backend"
    KEYCLOAK_CLIENT_SECRET: str = ""

    # Keycloak Admin (for creating users programmatically)
    KEYCLOAK_ADMIN_USERNAME: str = "admin"
    KEYCLOAK_ADMIN_PASSWORD: str = "admin"

    # Admin dashboard at /admin/users (manage every user, like PriceIQ's).
    # Protected by HTTP Basic Auth with these credentials; while the password
    # is empty the dashboard is switched off.
    ADMIN_USERNAME: str = "admin"
    ADMIN_PASSWORD: str = ""

    POSTGRES_URL: str = ""

    # Sensors (sensor-hub gateway + Traccar GPS server). See sensor-hub/README.md.
    # SENSOR_HUB_SECRET is shared with the hub; empty = sensors feature off.
    # Railway: SENSOR_HUB_URL = hub's private URL (http://sensor-hub.railway.internal:<PORT>),
    #          SENSOR_HUB_VIEW_URL = hub's public https URL.
    SENSOR_HUB_URL: str = "http://127.0.0.1:8090"       # backend -> hub
    SENSOR_HUB_VIEW_URL: str = "http://localhost:8090"  # browser -> hub (live video)
    SENSOR_HUB_SECRET: str = ""
    TRACCAR_URL: str = "http://127.0.0.1:8082"
    TRACCAR_USER: str = ""
    TRACCAR_PASSWORD: str = ""
    TRACCAR_OSMAND_PORT: int = 5055  # port GPS apps/trackers send to (Traccar Client app)
    # Hosted Traccar: public URL the Traccar Client app sends to (e.g. https://traccar-production.up.railway.app,
    # Railway domain targeting port 5055) and, for hardware trackers, the TCP proxy "host:port".
    TRACCAR_PUBLIC_URL: str = ""
    TRACCAR_TCP_ENDPOINT: str = ""
    SENSOR_HISTORY_DAYS: int = 30  # position history older than this is deleted; 0 = keep forever
    DECISION_MODEL: str = "perplexity/pplx-decider-v1.2"  # camera watch (OpenRouter decisions API)
    # This backend's address as the browser sees it (signed camera snapshot links in chat replies).
    PUBLIC_API_URL: str = "http://localhost:8010"

    # Shared secret the LiveKit voice-agent worker sends to /api/voice/search.
    # Empty = endpoint disabled.
    VOICE_AGENT_SECRET: str = ""

    # FalkorDB
    GRAPH_DATABASE_URL: str = "localhost"
    GRAPH_DATABASE_PORT: int = 6379
    GRAPH_DATABASE_USERNAME: str = ""
    GRAPH_DATABASE_PASSWORD: str = ""
    GRAPH_DATABASE_SSL: bool = False

    # Embeddings + extraction
    EMBEDDING_MODEL: str = "text-embedding-3-small"
    EMBEDDING_DIM: int = 1536
    EXTRACTION_MODEL: str = "google/gemini-2.5-flash"
    ONTOLOGY_MODEL: str = "google/gemini-2.5-flash"

    # Ingestion
    # Larger chunks → fewer LLM calls per document (cuts wall time roughly
    # linearly). 5000 keeps enough context for accurate entity extraction
    # without overwhelming the model.
    CHUNK_SIZE: int = 5000
    CHUNK_OVERLAP: int = 200
    # Higher concurrency = more parallel LLM calls in flight. OpenRouter
    # comfortably handles 30–50 concurrent requests per key for Gemini Flash.
    # If you start seeing 429s, dial back to 20.
    LLM_CONCURRENCY: int = 30
    MIN_TRIPLE_CONFIDENCE: float = 0.7
    ENTITY_RESOLUTION_THRESHOLD: float = 0.10  # cosine distance — lower = stricter merge
    ENTITY_CACHE_DIR: str = "./data/entity_cache"  # per-org FAISS indices live here

    # ---- Google Drive connector ----------------------------------------
    # OAuth client created in Google Cloud Console. Paste values into .env.
    # REDIRECT_URI must EXACTLY match what's registered in the OAuth client
    # (e.g. http://localhost:8000/api/google-drive/callback for dev).
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GOOGLE_REDIRECT_URI: str = "http://localhost:8000/api/google-drive/callback"
    # drive.readonly is the minimum scope; openid+email are for identifying
    # which Google account got connected (shown in our UI).
    GOOGLE_SCOPES: str = "openid email profile https://www.googleapis.com/auth/drive.readonly"
    # Where the OAuth flow redirects the user back to in the frontend.
    FRONTEND_URL: str = "http://localhost:3000"

    # ---- Email (Resend) — invitation emails --------------------------------
    # Set RESEND_API_KEY to auto-send invite emails. FROM_EMAIL must be on a
    # domain verified in the Resend account. When unset, invites fall back to a
    # copyable link in the UI.
    RESEND_API_KEY: str = ""
    FROM_EMAIL: str = "noreply@priceiq.org"
    FROM_NAME: str = "SoldierIQ"

    # ---- Composio (manages SharePoint OAuth + tokens for us) -------------
    # We don't store Microsoft tokens ourselves; Composio owns the OAuth flow
    # and refresh. We just call its SDK with our user_id as the Composio
    # "entity". The auth config (an OAuth app registered in the Composio
    # dashboard) is referenced by id; the share_point one requires a per-user
    # `subdomain` (tenant name) collected at connect time.
    COMPOSIO_API_KEY: str = ""
    # Composio-managed (multi-tenant) SharePoint auth config — works across orgs
    # without us managing an Azure app/secret. Replaced the custom Kroolo app
    # (ac_yZpaj2ORI7Fx), which only worked for its own tenant (invalid_client
    # for others).
    COMPOSIO_SHAREPOINT_AUTH_CONFIG_ID: str = "ac_4sOSygt9E5zf"
    # Composio-managed Google Drive auth config — replaces the manual Google
    # OAuth flow (no client id/secret or token storage on our side).
    COMPOSIO_GDRIVE_AUTH_CONFIG_ID: str = "ac_ToHVoKYFYPLI"

    # Observability

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
