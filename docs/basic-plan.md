SYSTEM IMPLEMENTATION PLAN (Roadmap)
Phase 1: Foundation and Persistence Layer (Core & Database)
Goal: Setting up the graph database and creating data structures for the agents' cohesive memory.
Selection and Configuration of the Graph Database:
Launching a Neo4j or Memgraph instance (e.g., locally via Docker).
Designing the graph schema (World Ontology):
Nodes: Agent (state, attributes), Location (locations), Fact/Memory (memories/facts), Task (tasks).
Edges: (:Agent)-[:LOCATED_IN]->(:Location), (:Agent)-[:KNOWS_ABOUT]->(:Fact), (:Agent)-[:ASSIGNED_TO]->(:Task), relationships between agents ((:Agent)-[:RELATION {trust: float}]->(:Agent)).
Data Access Layer (DB Connector):
Writing a Python module to execute queries (e.g., using the official Neo4j driver).
Implementing base functions to extract an ego-centric subgraph for a given agent (implementing the GraphRAG mechanism).
Phase 2: Deterministic Orchestrator and Communication Protocol (The Gatekeeper Engine)
Goal: Building the system core that controls simulation flow and ensures SSoT integrity.
Core Headless Engine Structure:
Creating a modular Python application skeleton (decoupled architecture, no built-in frontend).
Defining the environment adapter interface (BaseEnvironmentAdapter) so the system can plug into anything (e.g., simulation script, CLI, game engine).
Simulation Loop Management (Tick / Turn Engine):
Implementing a zero-player loop (automatic iteration over turns/events without human intervention).
Event queue and state management.
Transaction Gatekeeper & Validator (Schema & Grammar Guard):
Writing a validation module for JSON structures returned by models (e.g., using pydantic and JSON Schema).
Securing the graph database against direct LLM writes – the orchestrator is the sole component permitted to execute mutating operations.
Phase 3: Hybrid Inference Layer (System 1 & System 2 Inference)
Goal: Integrating language models while respecting hardware and performance constraints.
System 1 (Fast local model – Real-time):
Configuring a local inference engine (e.g., llama.cpp / vLLM or an OpenAI-compatible API for local weights).
Selecting a quantized model (4-bit) and preparing the system prompt with the injected ego-centric subgraph (GraphRAG).
Implementing Grammar-Guided Decoding (forcing JSON output and task lists in the agent's response).
System 2 (Narrator / Background Reflection):
Creating an asynchronous worker thread that runs periodically (e.g., every N turns).
Logic passing a broader graph slice to a larger model for memory synthesis, reflection, and strategic planning of new tasks for agents.
Phase 4: Agent Logic and Task List Implementation (Task-Oriented Agents)
Goal: Equipping agents with purposefulness and the ability to collaborate autonomously.
Agent Turn Cycle:
Step A (Perception): Environment observation read by the orchestrator.
Step B (Memory Read): Retrieving the knowledge subgraph and the current task list (Task) from the graph database.
Step C (Decision): Invoking System 1 (small LLM) → the agent picks a task, performs an action, and returns the status in JSON format.
Step D (SSoT Update): The orchestrator validates the JSON, updates task statuses and relationships in the graph database.
Autonomous Goal Generation:
Linking System 2 (Narrator) to creating new Task nodes in the graph database based on mood changes, relationship shifts, or global simulation events.
Phase 5: Environment Adapter and Testing (Integration & Validation)
Goal: Running the first test scenario (zero-player simulation).
Writing a Simple Simulation Adapter (CLI / Logger):
Creating a minimalist Python script that initializes the world (e.g., 3 agents in 2 locations) and runs the simulation loop for 50 turns.
Printing events, dialogues, and task status updates to the console/log files.
Research Validation and Metrics (supporting the thesis text):
Measuring model response time (TTFT – does it meet the <1500 ms threshold?).
Verifying graph consistency (checking that relationship desynchronization or knowledge poisoning did not occur).
Testing the stability of the loop without human intervention.