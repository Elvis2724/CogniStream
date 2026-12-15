import { Badge, Card, Text, Title } from "@tremor/react";

interface PlaceholderModulePageProps {
  title: string;
  description: string;
  targetWeek: string;
  upcomingCapabilities: string[];
}

export function PlaceholderModulePage({
  title,
  description,
  targetWeek,
  upcomingCapabilities,
}: PlaceholderModulePageProps) {
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <Title className="text-2xl font-bold">{title}</Title>
          <Text>{description}</Text>
        </div>
        <Badge color="indigo">{targetWeek}</Badge>
      </div>

      <Card>
        <Title>Planned Module Capabilities</Title>
        <ul className="mt-3 list-disc space-y-2 pl-5 text-sm text-slate-600 dark:text-slate-300">
          {upcomingCapabilities.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </Card>
    </div>
  );
}
