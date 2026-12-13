# Agent 4617 - le site

Interface web d'Agent 4617 (Next.js 16, React 19, Tailwind CSS 4).
La documentation complete du projet est dans le `README.md` a la racine.

```bat
npm install
copy .env.example .env.local     :: adresse de l'API (http://localhost:8000 en local)
npm run dev                      :: http://localhost:3000
npm run lint
npm run build
```

- Variable : `NEXT_PUBLIC_API_BASE_URL` (visible par tous : jamais de secret ici).
- Pages : `src/app` - composants : `src/components` - appels a l'API : `src/lib/api.js`.
- `AGENTS.md` et `CLAUDE.md` sont crees par Next.js pour guider les assistants de
  programmation. Ils n'ont aucun effet sur le site.
