/**
 * FIX (voir README.md) : la destination du rewrite `/api/*` était figée à
 * `http://localhost:8000`. En local (frontend + backend lancés directement
 * sur la machine hôte) ça fonctionne, mais dans docker-compose, `localhost`
 * dans le conteneur frontend pointe vers le conteneur frontend lui-même,
 * pas vers le conteneur backend : tous les appels `/api/*` échouaient une
 * fois déployé via `docker-compose.yml`.
 * `docker-compose.yml` définissait déjà `NEXT_PUBLIC_API_URL=http://backend:8000`
 * pour le service frontend, mais cette variable n'était jamais lue ici.
 *
 * @type {import('next').NextConfig}
 */
const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const nextConfig = {
  async rewrites() {
    return [
      {
        source: "/api/:path*",
        destination: `${BACKEND_URL}/api/:path*`,
      },
    ];
  },
};

export default nextConfig;
