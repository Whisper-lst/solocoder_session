import React, { useEffect } from 'react';
import { QueryExplorer } from '@/components/explorer';
import { useAppStore } from '@/store';

export const ExplorerPage: React.FC = () => {
  const { fetchDatasources } = useAppStore();

  useEffect(() => {
    fetchDatasources();
  }, [fetchDatasources]);

  return <QueryExplorer />;
};
