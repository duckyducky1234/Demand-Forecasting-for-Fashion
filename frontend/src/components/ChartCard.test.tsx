import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { ChartCard } from './ChartCard';

describe('ChartCard', () => {
  it('renders title and children', () => {
    render(
      <ChartCard title="Sales Trend">
        <div data-testid="child">Chart Content</div>
      </ChartCard>
    );
    expect(screen.getByText('Sales Trend')).toBeDefined();
    expect(screen.getByTestId('child')).toBeDefined();
  });
});
