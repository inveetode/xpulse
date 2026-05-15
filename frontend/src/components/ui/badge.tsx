import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const badgeVariants = cva(
  "inline-flex items-center rounded-full px-2 py-0.5 text-[10px] font-mono uppercase tracking-wide border",
  {
    variants: {
      variant: {
        default: "border-primary/30 bg-primary/10 text-primary",
        secondary: "border-border bg-secondary/40 text-foreground",
        success: "border-emerald-400/30 bg-emerald-400/10 text-emerald-300",
        danger: "border-rose-500/30 bg-rose-500/10 text-rose-300",
        warning: "border-amber-400/30 bg-amber-400/10 text-amber-200",
        info: "border-sky-400/30 bg-sky-400/10 text-sky-300",
        accent: "border-violet-400/30 bg-violet-400/10 text-violet-300",
      },
    },
    defaultVariants: { variant: "default" },
  }
);

export interface BadgeProps
  extends React.HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof badgeVariants> {}

export const Badge = ({ className, variant, ...p }: BadgeProps) => (
  <span className={cn(badgeVariants({ variant }), className)} {...p} />
);
