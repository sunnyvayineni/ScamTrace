import { Briefcase, CircleAlert, FileWarning, Gift, HandCoins, Landmark, Package, QrCode, Siren, TrendingUp, UsersRound, Zap, type LucideIcon } from "lucide-react";

export const ICONS: Record<string, LucideIcon> = {
  bank: Landmark, bill: Zap, police: Siren, parcel: Package, job: Briefcase, investment: TrendingUp, prize: Gift, loan: HandCoins, payment: QrCode, government: FileWarning, family: UsersRound, other: CircleAlert,
};
export function KindIcon({ id, size = 22 }: { id: string; size?: number }) {
  const Icon = ICONS[id] ?? CircleAlert;
  return <span className="kindicon" aria-hidden="true"><Icon size={size} strokeWidth={1.9} /></span>;
}
