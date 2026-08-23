# Understanding this project (for a Java developer)

This doc walks through every module in the backend and maps its Python/FastAPI
concepts to the closest Java/Spring Boot equivalent. It assumes you know Java
and Spring but are new to Python — so it leans on analogy rather than
re-explaining what a REST endpoint or DI is.

Not covered here: the `frontend/` React app (that's a different language
entirely) and the prompt-engineering content of `prompts.py` (that's covered
in the main [README.md](README.md)).

## 1. Tooling cheat sheet

| Java / Maven world                     | Python / this project                          |
|-----------------------------------------|--------------------------------------------------|
| `pom.xml` / `build.gradle`              | [pyproject.toml](pyproject.toml)                 |
| Maven/Gradle                            | [Poetry](https://python-poetry.org/)             |
| `mvn install`                           | `poetry install`                                 |
| local Maven repo (`~/.m2`)              | Poetry-managed **virtualenv** (an isolated folder of installed packages + a Python interpreter symlink, roughly like a project-local `.m2` + JVM combined) |
| `.jar` / `.war`                         | a *wheel* (`.whl`) — produced by `poetry build`  |
| `<dependencies>` in `pom.xml`           | `dependencies = [...]` in `pyproject.toml`       |
| `<build><plugins>` (exec-maven-plugin)  | `[project.scripts]` — maps a command name (`chatbot-api`) to a Python function to call |
| `package-info.java` / just a package    | `__init__.py` — presence of this file is *what makes a folder a package* at all |
| `public static void main(String[] args)` | `if __name__ == "__main__":` block               |
| Checked exceptions                      | *Nothing is checked* — Python exceptions are always unchecked (like Java's `RuntimeException`); nothing in a method signature declares what it can throw |
| Interfaces / abstract classes           | Rarely used here — Python relies on **duck typing** ("if it has the right methods, it works") rather than declaring implements/extends |
| Getters/setters, POJOs                  | `@dataclass` (plain data holders) and Pydantic `BaseModel` (data holders **with validation**) |
| `@Autowired` / constructor injection    | FastAPI's `Depends(...)` — see §5 below          |

The single biggest mental shift: **there's no compile step**. Python type
hints (`def foo(x: int) -> str:`) are documentation and let IDEs/type-checkers
catch mistakes, but nothing stops you from passing the wrong type at runtime
— it just blows up with an exception when the bad value is actually used.
The exception is Pydantic models (`BaseModel`), which *do* enforce types at
runtime, because FastAPI uses them specifically for that.

## 2. Package layout → request flow

```
src/chatbot/
  __init__.py          # marks `chatbot` as a package; holds __version__
  __main__.py           # `python -m chatbot` entry point (delegates to cli.py)
  config.py              # env-var settings, read once, imported everywhere
  llm_provider.py         # picks Anthropic vs Groq based on env var
  memory.py                # sliding-window chat history
  prompts.py                # persona system-prompt text
  cli.py                     # terminal chat loop (own "transport")
  services/
    chat_service.py           # business logic: sessions + calling the LLM
  api/
    app.py                      # FastAPI app + CORS (the "server startup")
    routes.py                    # @GetMapping/@PostMapping-equivalent handlers
    schemas.py                    # request/response DTOs
    deps.py                        # dependency-injection wiring
    server.py                       # uvicorn bootstrap (like a `main()` that calls `SpringApplication.run`)
```

A request from the React UI flows like this (numbers = call order):

```
Browser
  │  POST /api/chat  {message, session_id, persona}
  ▼
api/app.py            (1) CORS check, then hands off to the router
  ▼
api/routes.py::chat   (2) FastAPI parses JSON into a ChatRequest (schemas.py),
                            resolves `service` via Depends (deps.py)
  ▼
services/chat_service.py::ChatService.send_message   (3) business logic:
    - find/create the session
    - build the prompt (prompts.py)
    - read/update history (memory.py)
    - call the model (llm_provider.py)
  ▼
api/routes.py::chat   (4) wraps the result (or a caught exception) into
                            a ChatResponse / HTTPException
  ▼
Browser                (5) gets back JSON
```

That's the same layering as a Spring app: `Controller → Service → (repository/
external client)`. `routes.py` is the `@RestController`, `chat_service.py` is
the `@Service`, `llm_provider.py` is roughly the external API client.

## 3. `config.py` — environment settings

```python
FRONTEND_ORIGINS = [
    origin.strip()
    for origin in os.environ.get("FRONTEND_ORIGIN", "http://localhost:5173").split(",")
    if origin.strip()
]
API_PORT = int(os.environ.get("API_PORT", "8000"))
```

Think **`application.properties` + `@ConfigurationProperties`**, collapsed
into one file. `os.environ.get("NAME", "default")` is `System.getenv("NAME")`
with a fallback — Python has no separate properties-file mechanism baked in
by default; env vars (loaded from `.env` via `python-dotenv`, see below) are
the idiomatic way to configure a 12-factor app.

The `[expr for x in iterable if condition]` syntax is a **list
comprehension** — the Python equivalent of:
```java
Arrays.stream(System.getenv("FRONTEND_ORIGIN").split(","))
    .map(String::trim)
    .filter(s -> !s.isEmpty())
    .collect(Collectors.toList());
```
You'll see this pattern constantly in Python code — it's the default way to
transform a list, not a niche feature.

Every other module imports constants from here (`from chatbot.config import
API_PORT`) instead of reading `os.environ` directly — same reasoning as
injecting a typed `@ConfigurationProperties` bean instead of scattering
`System.getenv` calls through a Spring codebase.

## 4. `llm_provider.py` and `memory.py` — plain modules, no classes needed

```python
def get_llm(temperature: float = 0.7):
    if PROVIDER == "groq":
        from langchain_groq import ChatGroq
        ...
        return ChatGroq(model=GROQ_MODEL, temperature=temperature)
    elif PROVIDER == "anthropic":
        ...
```

In Java this would likely be a `LlmProviderFactory` interface with
`AnthropicProvider`/`GroqProvider` implementations and a `@ConditionalOnProperty`
bean selection. Python doesn't reach for a class/interface here because
there's no behavior to swap polymorphically at runtime beyond "return one
object or another" — a single function with an if/elif does the job. This is
a common Python instinct: **don't build a class hierarchy until you actually
need one**.

Notice the imports (`from langchain_groq import ChatGroq`) happen *inside*
the function, not at the top of the file. That's a deliberate lazy import —
it avoids requiring the Groq SDK to even be installed/importable if you're
only using Anthropic, and vice versa. There's no Java equivalent to this;
Java imports are always resolved at compile time.

```python
class ConversationMemory:
    def __init__(self, max_turns: int = 10):
        self.max_turns = max_turns
        self._messages: list[HumanMessage | AIMessage] = []
```

A plain class holding state, like a Java class with a field and methods —
`self` is exactly `this`, just explicit in every method signature
(`def add_user(self, text: str)` — Python never hides the receiver).
`_messages` (leading underscore) is a *convention* for "private", not an
enforced access modifier — Python has no `private`/`public` keywords at all;
anyone can still reach in and touch `memory._messages` from outside the
class. Discipline, not the compiler, keeps that from happening.

## 5. `services/chat_service.py` — the `@Service` layer

### The exceptions

```python
class UnknownPersonaError(ValueError):
    """Raised when a caller asks for a persona key that doesn't exist."""

class UnknownSessionError(ValueError):
    """Raised when a caller references a session_id the service doesn't know."""
```

Custom exception classes, same idea as `class UnknownPersonaException extends
RuntimeException`. Subclassing `ValueError` (a Python built-in) is like
extending `IllegalArgumentException` instead of the bare `RuntimeException` —
signals *what kind* of problem this is to anything that might catch it
generically.

### The data holders

```python
@dataclass
class ChatResult:
    session_id: str
    reply: str
    persona: str
```

`@dataclass` is a decorator (see box below) that auto-generates
`__init__`, `__repr__`, and `__eq__` for you from the field list — this is
almost exactly a **Java `record`**:
```java
record ChatResult(String sessionId, String reply, String persona) {}
```
Same motivation: an immutable-by-convention bag of fields with no boilerplate.

> **What's a "decorator"?** `@dataclass` above a class, or `@router.get(...)`
> above a function, is Python's version of an annotation like `@Entity` or
> `@GetMapping` — it wraps/modifies the thing below it. The mechanism is more
> powerful than Java annotations (a decorator is just a function that takes
> your class/function and returns a replacement for it), but the *use* looks
> the same on the page.

### The service class

```python
class ChatService:
    def __init__(self) -> None:
        self._sessions: dict[str, _Session] = {}
```

`dict[str, _Session]` is `Map<String, Session>`. This is your `@Service`
class; `_sessions` is its in-memory state (stand-in for what would be a
`JpaRepository`/Redis client in a real deployment — see the README's
"Extending it" section).

`_Session` (leading underscore, defined just above `ChatService`) is a
private nested-concept class — Python has no formal "private inner class";
by convention, a leading underscore on a name says "internal to this module,
don't import it from outside." It's still just a top-level class in the same
file, not nested inside `ChatService` the way a Java private inner class
would be syntactically nested.

```python
def send_message(
    self,
    message: str,
    session_id: str | None = None,
    persona: str | None = None,
    temperature: float = DEFAULT_TEMPERATURE,
) -> ChatResult:
```

`str | None` is Python's `Optional<String>` (a `str` or `None`, its `null`).
Reads right-to-left as "a string or nothing." Parameters with `= default`
are like Java overloads collapsed into one method — callers can omit
`persona` and `temperature` and get the defaults, similar to what you'd
otherwise need 2–3 overloaded method signatures for in Java.

```python
@staticmethod
def list_personas() -> list[PersonaSummary]:
```

`@staticmethod` is exactly Java's `static` — no `self`, callable as
`ChatService.list_personas()` without an instance.

### The module-level singleton

```python
chat_service = ChatService()
```

This line runs once, the first time this module is imported (Python caches
imported modules, so "first time" really is once per process) — and produces
a single shared instance every other file imports. This *is* your Spring
singleton bean, just without a container: instead of `@Service` + `@Autowired`
managing the lifecycle, the module system itself does it, because `import
chatbot.services.chat_service` always hands back the same object.

## 6. `api/schemas.py` — DTOs, but self-validating

```python
class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None
    persona: str | None = None
    temperature: float = DEFAULT_TEMPERATURE
```

`BaseModel` (from **Pydantic**, not the standard library) is a DTO with
Bean Validation baked in — no `@NotNull`/`@Valid` annotations needed. When
FastAPI sees a route parameter typed as `ChatRequest`, it parses the
incoming JSON body against these fields *and* rejects the request with a
`422` automatically if a required field is missing or the wrong type. This
is `@RequestBody @Valid ChatRequest req`, minus having to opt in with
`@Valid` — validation is just what a `BaseModel` does.

`ChatResponse`, `ResetRequest`, `PersonaInfo`, `HealthResponse` are all the
same idea for other endpoints — plain DTOs, one per request/response shape.

## 7. `api/deps.py` — the DI wiring

```python
def get_chat_service() -> ChatService:
    return chat_service
```

This one function is the entire "DI container config" for this project.
Compare to a Spring `@Configuration` class:
```java
@Bean
public ChatService chatService() {
    return new ChatService();
}
```
except here it just hands back the module-level singleton from §5.
`routes.py` never imports `chat_service` directly — it always goes through
this function via `Depends(get_chat_service)`, so a test can override it:
```python
app.dependency_overrides[get_chat_service] = lambda: FakeChatService()
```
— the Python equivalent of swapping in a `@MockBean` in a Spring test.

## 8. `api/routes.py` — the `@RestController`

```python
router = APIRouter(prefix="/api")

@router.get("/health", response_model=HealthResponse)
def health(service: ChatService = Depends(get_chat_service)) -> HealthResponse:
    return HealthResponse(status="ok", provider=service.provider_label())
```

- `APIRouter(prefix="/api")` ≈ `@RequestMapping("/api")` on a controller class.
- `@router.get("/health", ...)` ≈ `@GetMapping("/health")`.
- There's no controller *class* — a bare function decorated with
  `@router.get`/`@router.post` is a complete endpoint. Python doesn't
  require you to group handlers inside a class the way Java requires
  everything to live inside some class.
- `service: ChatService = Depends(get_chat_service)` is the
  `@Autowired`-equivalent parameter described in §7.
- `response_model=HealthResponse` does double duty: it validates/serializes
  the return value, and it's what powers the auto-generated OpenAPI/Swagger
  docs (FastAPI serves these automatically at `/docs` — try it once
  `chatbot-api` is running).

The `chat` handler shows the HTTP-translation responsibility mentioned in
§2 — it catches the service-layer's plain Python exceptions and turns them
into specific status codes:

```python
try:
    result = service.send_message(...)
except UnknownPersonaError as exc:
    raise HTTPException(status_code=400, detail=f"unknown persona '{exc}'") from exc
except Exception as exc:
    raise HTTPException(status_code=502, detail=f"error calling LLM: {exc}") from exc
```

`f"unknown persona '{exc}'"` is an **f-string** — Python's string
interpolation, equivalent to Java's `"unknown persona '%s'".formatted(exc)`
or a text block with `+`. `raise ... from exc` chains the original exception
as the cause (shows up in tracebacks/logs), similar to
`throw new HTTPException(...).initCause(exc)` — it doesn't affect the HTTP
response, just debuggability.

`HTTPException` itself is FastAPI's version of throwing a
`ResponseStatusException(HttpStatus.BAD_REQUEST, "...")` in Spring — raising
it anywhere in a route handler short-circuits straight to an HTTP error
response.

## 9. `api/app.py` — application startup / Spring's `@SpringBootApplication`

```python
def create_app() -> FastAPI:
    app = FastAPI(title="Chatbot API")
    app.add_middleware(CORSMiddleware, allow_origins=FRONTEND_ORIGINS, ...)
    app.include_router(router)
    return app

app = create_app()
```

`FastAPI()` construction + `add_middleware` + `include_router` is your
`SpringApplication.run(Application.class, args)` plus a
`WebMvcConfigurer.addCorsMappings(...)` override, condensed into one factory
function. Using a `create_app()` factory instead of just doing this at
import time (which the last line still does, for convenience) is a common
FastAPI pattern for testability — a test can call `create_app()` fresh with
different config rather than reusing the one global instance.

## 10. `api/server.py` — the process entry point

```python
def run() -> None:
    uvicorn.run("chatbot.api.app:app", host=API_HOST, port=API_PORT, reload=API_RELOAD)
```

Spring Boot bundles an embedded Tomcat/Netty server and starts it for you
inside `SpringApplication.run`. FastAPI has *no* built-in server — `app` is
just an ASGI-compliant object (a callable, per the ASGI spec — comparable to
a `Servlet`). **Uvicorn** is the separate library that actually opens a
socket and serves HTTP, handing requests to `app`. That's why this project
depends on both `fastapi` (the framework) and `uvicorn` (the server) — in
Java terms, it's like depending on Spring MVC and Tomcat as two separate
artifacts instead of one Spring Boot starter that bundles them.

`"chatbot.api.app:app"` (a string, not the imported object) tells uvicorn
"import the module `chatbot.api.app`, then use its `app` attribute" — it's a
string because uvicorn's `--reload` mode needs to re-import the module fresh
on every code change rather than holding a stale reference.

This `run()` function is what `pyproject.toml`'s
`chatbot-api = "chatbot.api.server:run"` points at — that line is the
`[project.scripts]` equivalent of Maven's exec-plugin `<mainClass>` config,
turning `poetry run chatbot-api` into a call to this function.

## 11. `cli.py` — a second "controller" for the same service... almost

Worth noticing: `cli.py` does **not** call `ChatService` — it has its own
copy of the session-less loop, calling `llm_provider`/`memory`/`prompts`
directly. Historically it came first (before the API existed) and was never
refactored to sit on top of `ChatService`. If you're looking for exactly one
"service layer used by both transports" this is the one seam that doesn't
fully follow that pattern yet — worth keeping in mind if you extend either
one, since a fix in `chat_service.py` (e.g. how errors are handled) won't
automatically show up in the CLI.

```python
while True:
    try:
        user_input = input("You: ").strip()
    except (EOFError, KeyboardInterrupt):
        ...
```

`input(...)` is Java's `Scanner.nextLine()`. `except (EOFError,
KeyboardInterrupt):` catches *either* of two exception types in one clause —
Java's multi-catch `catch (EOFException | InterruptedException e)`.

## 12. Quick syntax glossary

| You'll see...                    | Read it as...                                              |
|-----------------------------------|-------------------------------------------------------------|
| `def foo(x: int) -> str:`         | `String foo(int x)` — type hints, not enforced at runtime (except by Pydantic) |
| `self`                             | `this`, but always an explicit first parameter               |
| `str \| None`                      | `@Nullable String` / `Optional<String>`                       |
| `list[Foo]`, `dict[str, Foo]`     | `List<Foo>`, `Map<String, Foo>`                               |
| `[expr for x in xs if cond]`      | `xs.stream().filter(...).map(...).collect(toList())`          |
| `f"text {var}"`                    | `"text " + var` / `"text %s".formatted(var)`                  |
| `@decorator` above a def/class    | an annotation, but implemented as a function wrapping the thing below |
| `*args` in a list literal (`*a, b`) | spreading a collection inline, like `Stream.concat` for lists |
| `__init__.py`                      | presence marks a directory as a package (can be empty)        |
| `__main__.py`                      | lets `python -m chatbot` work, like a runnable jar's manifest `Main-Class` |
| `if __name__ == "__main__":`      | `public static void main(String[] args)` guard — only runs when the file is executed directly, not when imported |
