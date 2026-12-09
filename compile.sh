#!/bin/bash
# compile.sh - Point d'entrée

# Bootstrap: assurer que .config existe
if [ ! -d ".config" ]; then
    echo "Initialisation de la configuration..."
    git clone "https://github.com/catie-aq/doc_latex-template_config.git" ".config"
    echo "✓ Configuration initialisée"
fi

# Mettre à jour .config
cd .config
echo "Mise à jour de la configuration..."
git pull origin main > /dev/null 2>&1
echo "✓ Configuration mise à jour"
cd ..

# Sourcer le vrai script
. .config/compile.sh "$@"
