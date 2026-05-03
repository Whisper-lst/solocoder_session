import React, { useEffect } from 'react';
import { DataSourceList } from '@/components/datasource';
import { useAppStore } from '@/store';

export const DataSourcesPage: React.FC = () => {
  const { fetchDatasources } = useAppStore();

  useEffect(() => {
    fetchDatasources();
  }, [fetchDatasources]);

  return <DataSourceList />;
};
