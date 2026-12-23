import { Database, Eye, LayoutDashboard, Layers, Table2 } from 'lucide-react';

export function AssetTypeIcon({ type, className }: { type: string; className?: string }) {
  switch (type.toLowerCase()) {
    case 'dashboard':
      return <LayoutDashboard className={className ?? 'h-4 w-4'} aria-hidden="true" />;
    case 'feature_table':
      return <Layers className={className ?? 'h-4 w-4'} aria-hidden="true" />;
    case 'view':
      return <Eye className={className ?? 'h-4 w-4'} aria-hidden="true" />;
    case 'table':
      return <Table2 className={className ?? 'h-4 w-4'} aria-hidden="true" />;
    default:
      return <Database className={className ?? 'h-4 w-4'} aria-hidden="true" />;
  }
}

export function formatAssetType(type: string): string {
  return type.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase());
}
