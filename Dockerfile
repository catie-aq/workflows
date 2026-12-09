FROM pandoc/extra:3.9.0.0-alpine

RUN apk add --no-cache bash git nodejs npm chromium 
RUN npm install -g @mermaid-js/mermaid-cli
RUN tlmgr option repository https://ftp.math.utah.edu/pub/tex/historic/systems/texlive/2025/tlnet-final
RUN tlmgr install placeins mathtools nomencl hyphenat lastpage lipsum newunicodechar pdfpages jknapltx raleway pdflscape rsfs soul
