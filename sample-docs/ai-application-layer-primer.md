# The Application Layer in AI: a Beginner Primer

## The layers of an AI system
Think of an AI product as a stack:

1. **Infrastructure layer**: GPUs, networking and storage that run the models.
2. **Model layer**: foundation models such as GPT, Claude, Llama or DeepSeek that understand and generate text.
3. **Data layer**: your own documents, turned into embeddings and stored in a vector database so they can be searched by meaning.
4. **Orchestration layer**: the logic that connects models, data and tools. Examples are retrieval, agents, function calling and routing between models.
5. **Application layer**: what people actually use. It includes the user interface, the prompts and instructions, guardrails, citations, authentication and the business rules around the model.

## What the application layer does
The application layer turns a raw model into a product. A model on its own only predicts text. The application layer decides what the user sees, what context the model receives, which tools it may call, how answers are checked and how the product is measured and improved.

## Retrieval-augmented generation (RAG)
RAG means the system looks up relevant passages from your documents first and gives them to the model together with the question. Benefits: answers use current and private information, hallucinations are reduced, and answers can cite their sources. The steps are: split documents into chunks, create embeddings, store them, retrieve the best chunks for a question, and let the model write the answer from those chunks.

## Agents
An agent is a model with instructions, memory and tools. It can decide to search a knowledge base, call an API or hand work to another agent. Guardrails limit what an agent is allowed to say or do.

## Good application-layer habits
- Write clear system instructions and say what the assistant should do when it does not know.
- Show sources so users can verify answers.
- Add guardrails for sensitive or off-topic requests.
- Keep API keys on the server, never in the browser.
- Evaluate answers with test questions before launch and after every change.
