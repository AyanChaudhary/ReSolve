import { health, isReady } from "@/health";

export async function GET() {
  return health(await isReady());
}
