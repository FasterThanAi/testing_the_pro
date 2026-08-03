import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";

// Standard shadcn/ui helper — used by every generated shadcn component.
export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}
