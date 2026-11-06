import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]): string {
  return twMerge(clsx(inputs));
}

export function formatPercent(value: number, digits = 0): string {
  return `${(value * 100).toFixed(digits)}%`;
}

export function formatHours(value: number): string {
  return `${value.toFixed(1)} h`;
}

export function formatWeeks(value: number): string {
  return `${value.toFixed(1)} w`;
}
