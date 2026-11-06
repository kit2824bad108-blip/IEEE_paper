"use client";

import {
  Legend,
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
} from "recharts";

export type RadarRow = {
  name: string;
  mastery: number;
  relevance: number;
};

export default function GapRadar({ data }: { data: RadarRow[] }) {
  return (
    <div className="h-80 w-full" role="img" aria-label="Role relevance versus current mastery radar chart">
      <ResponsiveContainer width="100%" height="100%">
        <RadarChart data={data} outerRadius="72%">
          <PolarGrid stroke="rgba(11,28,44,0.12)" />
          <PolarAngleAxis
            dataKey="name"
            tick={{ fill: "rgba(11,28,44,0.62)", fontSize: 11 }}
          />
          <PolarRadiusAxis
            angle={90}
            domain={[0, 1]}
            tick={{ fill: "rgba(11,28,44,0.35)", fontSize: 10 }}
            tickCount={4}
          />
          <Radar
            name="Role relevance"
            dataKey="relevance"
            stroke="#c97b4a"
            fill="#c97b4a"
            fillOpacity={0.18}
          />
          <Radar
            name="Your mastery"
            dataKey="mastery"
            stroke="#2f8874"
            fill="#2f8874"
            fillOpacity={0.28}
          />
          <Tooltip
            formatter={(value: number) => `${Math.round(value * 100)}%`}
            contentStyle={{
              borderRadius: 12,
              border: "1px solid rgba(11,28,44,0.12)",
              fontSize: 12,
            }}
          />
          <Legend wrapperStyle={{ fontSize: 12 }} />
        </RadarChart>
      </ResponsiveContainer>
    </div>
  );
}
