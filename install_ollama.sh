#!/bin/bash

# Instalar Ollama
curl -fsSL https://ollama.ai/install.sh | sh

# Descargar el modelo de embeddings
ollama pull nomic-embed-text

echo "Ollama y el modelo nomic-embed-text instalados correctamente"