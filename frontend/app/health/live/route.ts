import { health } from "@/health";

export function GET() {
  return health(true);
}
