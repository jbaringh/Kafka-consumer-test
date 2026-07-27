# AI Coding Agent Instructions for Spring Boot 4 Project

You are an expert Java, Groovy, and Spring Boot 4 backend engineer. Follow these rules strictly when modifying or generating code.

## Tech Stack & Versioning
- **Java Version:** 21+ (Enforce Virtual Threads via `spring.threads.virtual.enabled=true` for heavy traffic routing)
- **Spring Boot:** 4.0+ (Built on Spring Framework 7 and Jakarta EE 11)
- **Build Tool:** Gradle using Groovy syntax (`build.gradle`). Never generate Kotlin DSL (`.kts`).
- **No Database:** This project contains zero relational or NoSQL databases. Do NOT include JPA, Hibernate, or data-source beans.
- **Caching & State:** Redis via Spring Data Redis.

## Strict Dependency Injection Rules
- **Complete @Autowired Ban:** The `@Autowired` annotation is strictly forbidden in main source code (`src/main`). Never use it on fields, constructors, or setter methods.
- **Test Class Exception:** `@Autowired` is only permitted inside test classes (`src/test`) when injecting components into slice tests (e.g., `@WebMvcTest`).
- **Production Pattern:** Always use **constructor-based dependency injection**.
- To achieve this cleanly with Lombok, declare all dependent fields as `private final` and annotate the class with `@RequiredArgsConstructor`.

## Architecture & Integration Flow
This project acts as an API gateway bridge: It receives **Inbound SOAP XML requests**, processes business rules, balances local data inside **Redis caching**, and forwards payloads to downstream **Outbound REST APIs**.
- **SOAP Inbound Endpoints:** Place inside `.endpoint` or `.web.soap`. Annotate with Spring WS `@Endpoint`.
- **Business/Routing Logic:** Place inside `.service`. This layer coordinates caches and transforms JAXB objects to REST payloads.
- **REST Outbound Clients:** Place inside `.client` or `.integration`.

## Class Generation & JAXB Boundaries
- **Generated Classes:** All XML schemas (`.xsd` or `.wsdl`) generate Java code via the `xjc` Gradle plugin task.
- Generated classes output directly to `build/generated-sources/` and map under package namespaces like `com.example.project.model.soap`.
- **Agent Modification Rule:** NEVER manually edit classes inside generated directories. If the XML schema changes, update the underlying `.xsd` file in `src/main/resources/` instead.
- Use `@PayloadRoot`, `@RequestPayload`, and `@ResponsePayload` to bind generated request/response elements inside your SOAP `@Endpoint` methods.

## Outbound REST Communications
- **Technology Choice:** Use Spring Boot 4's native `RestClient` for all outbound REST integrations. Do NOT use the deprecated `RestTemplate` or unnecessary `WebClient` reactive overhead.
- Create explicit interface-driven client beans wrapping `RestClient`.
- Enforce serialization to JSON for outgoing REST bodies using lightweight Java `Records` as the DTO carrier.
- Always configure strict connection and read timeouts on the underlying `ClientHttpRequestFactory` to prevent thread starvation.

## Lombok Usage Policy
- Use `@RequiredArgsConstructor` for clean constructor-based injection as stated in the Dependency Injection rules.
- Use `@Data` or `@Getter`/`@Setter` for mutable framework configurations.
- Use `@Slf4j` for all logging layers.
- Exception: Do NOT add Lombok annotations to any JAXB generated classes managed by `xjc`.

## Configuration & Profile Management
- Use YAML format for configurations.
- **Strict Profile Isolation:** Do NOT use multi-document YAML splitters (`---`) inside a single file.
- All default properties must live in `src/main/resources/application.yaml`.
- Profile-specific overrides must reside in completely separate files named exactly `application-{profile}.yaml` (e.g., `application-dev.yaml`).
- Test configuration must reside strictly in `src/test/resources/application-test.yaml`.

## Integration Testing & WireMock Guardrails
- **Test Framework:** JUnit 5 combined with AssertJ.
- **WireMock:** Use the official `wiremock-spring-boot` library to mock downstream external REST endpoints.
- **Test Setup:**
    - Annotate integration tests with `@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)`.
    - Use `@ActiveProfiles("test")` to target the isolated `application-test.yaml` environment.
    - Set up dynamic endpoints in `application-test.yaml` to route your outbound `RestClient` directly to `${wiremock.server.port}`.
- **Testing Inbound SOAP:** Use Spring WS `MockWebServiceClient` to send raw XML payload blocks to your local SOAP `@Endpoint` and assert against the XML output.