import Link from "next/link";
import {
  BarChart3,
  LayoutDashboard,
  Settings,
  Users,
  Activity,
  Flag,
  Video,
  FileText,
  Pipeline,
  Menu,
  Bell,
  Search,
  ChevronRight,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { ModeToggle } from "@/components/mode-toggle";

const navItems = [
  { title: "Dashboard", href: "/dashboard", icon: LayoutDashboard, active: true },
  { title: "Product Analytics", href: "/analytics", icon: BarChart3 },
  { title: "Web Analytics", href: "/web-analytics", icon: Activity },
  { title: "Feature Flags", href: "/feature-flags", icon: Flag },
  { title: "Session Replay", href: "/replay", icon: Video },
  { title: "Surveys", href: "/surveys", icon: FileText },
  { title: "Data Pipeline", href: "/pipeline", icon: Pipeline },
  { title: "Settings", href: "/settings", icon: Settings },
];

const statsCards = [
  { title: "Monthly Active Users", value: "12,543", change: "+12.5%", trend: "up" },
  { title: "Feature Flags Active", value: "47", change: "+3", trend: "up" },
  { title: "Sessions Recorded", value: "8,921", change: "+8.2%", trend: "up" },
  { title: "Surveys Completed", value: "2,156", change: "+15.3%", trend: "up" },
];

const recentActivities = [
  { id: 1, action: "New feature flag created", user: "John Doe", time: "2 min ago", type: "flag" },
  { id: 2, action: "Survey response received", user: "Jane Smith", time: "15 min ago", type: "survey" },
  { id: 3, action: "Pipeline run completed", user: "System", time: "30 min ago", type: "pipeline" },
  { id: 4, action: "User session recorded", user: "Alex Chen", time: "1 hour ago", type: "session" },
  { id: 5, action: "A/B test started", user: "Maria Garcia", time: "2 hours ago", type: "experiment" },
];

export default function Dashboard() {
  return (
    <div className="flex min-h-screen">
      <aside className="hidden lg:flex flex-col w-64 border-r bg-muted/40">
        <div className="p-4 border-b">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-primary flex items-center justify-center">
              <LayoutDashboard className="w-5 h-5 text-primary-foreground" />
            </div>
            <span className="font-bold text-lg">Product Manager</span>
          </div>
        </div>

        <nav className="flex-1 p-4 space-y-1">
          {navItems.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className={`flex items-center gap-3 px-3 py-2 rounded-lg text-sm transition-colors ${
                item.active
                  ? "bg-primary text-primary-foreground"
                  : "text-muted-foreground hover:bg-muted hover:text-foreground"
              }`}
            >
              <item.icon className="w-4 h-4" />
              {item.title}
            </Link>
          ))}
        </nav>

        <div className="p-4 border-t">
          <div className="flex items-center gap-3">
            <Avatar className="h-9 w-9">
              <AvatarImage src="https://github.com/shadcn.png" />
              <AvatarFallback>JD</AvatarFallback>
            </Avatar>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium truncate">John Doe</p>
              <p className="text-xs text-muted-foreground truncate">john@example.com</p>
            </div>
          </div>
        </div>
      </aside>

      <div className="flex-1 flex flex-col">
        <header className="h-16 border-b flex items-center justify-between px-6">
          <div className="flex items-center gap-4">
            <Button variant="ghost" size="icon" className="lg:hidden">
              <Menu className="w-5 h-5" />
            </Button>
            <div className="relative w-80">
              <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
              <Input
                type="search"
                placeholder="Search anything..."
                className="pl-8 bg-muted/50 border-none"
              />
            </div>
          </div>

          <div className="flex items-center gap-4">
            <Button variant="ghost" size="icon" className="relative">
              <Bell className="w-5 h-5" />
              <span className="absolute top-1 right-1 w-2 h-2 bg-red-500 rounded-full" />
            </Button>
            <ModeToggle />
          </div>
        </header>

        <main className="flex-1 p-6 overflow-auto">
          <div className="space-y-6">
            <div className="flex items-center justify-between">
              <div>
                <h1 className="text-2xl font-bold">Dashboard</h1>
                <p className="text-muted-foreground">
                  Welcome back! Here's what's happening with your products.
                </p>
              </div>
              <div className="flex items-center gap-2">
                <Button variant="outline">
                  <BarChart3 className="w-4 h-4 mr-2" />
                  Export
                </Button>
                <Button>
                  <Settings className="w-4 h-4 mr-2" />
                  Settings
                </Button>
              </div>
            </div>

            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
              {statsCards.map((stat, index) => (
                <Card key={index}>
                  <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-sm font-medium">{stat.title}</CardTitle>
                    <Badge variant={stat.trend === "up" ? "default" : "destructive"}>
                      {stat.change}
                    </Badge>
                  </CardHeader>
                  <CardContent>
                    <div className="text-2xl font-bold">{stat.value}</div>
                    <p className="text-xs text-muted-foreground mt-1">
                      vs. previous period
                    </p>
                  </CardContent>
                </Card>
              ))}
            </div>

            <div className="grid gap-6 lg:grid-cols-3">
              <Card className="lg:col-span-2">
                <CardHeader>
                  <CardTitle>Traffic Overview</CardTitle>
                  <CardDescription>
                    Daily active users over the last 30 days
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="h-[300px] flex items-center justify-center text-muted-foreground">
                    <div className="text-center">
                      <BarChart3 className="w-12 h-12 mx-auto mb-2 opacity-50" />
                      <p>Chart placeholder - connect to real data</p>
                    </div>
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle>Recent Activity</CardTitle>
                  <CardDescription>
                    Latest actions across your projects
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    {recentActivities.map((activity) => (
                      <div
                        key={activity.id}
                        className="flex items-start gap-3 pb-4 border-b last:border-0 last:pb-0"
                      >
                        <div className="w-8 h-8 rounded-full bg-primary/10 flex items-center justify-center">
                          <Activity className="w-4 h-4 text-primary" />
                        </div>
                        <div className="flex-1 min-w-0">
                          <p className="text-sm font-medium">{activity.action}</p>
                          <div className="flex items-center gap-2 mt-1">
                            <span className="text-xs text-muted-foreground">
                              by {activity.user}
                            </span>
                            <span className="text-xs text-muted-foreground">•</span>
                            <span className="text-xs text-muted-foreground">
                              {activity.time}
                            </span>
                          </div>
                        </div>
                        <ChevronRight className="w-4 h-4 text-muted-foreground" />
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
            </div>

            <div className="grid gap-6 lg:grid-cols-2">
              <Card>
                <CardHeader>
                  <div className="flex items-center justify-between">
                    <div>
                      <CardTitle>Feature Flags</CardTitle>
                      <CardDescription>
                        Active feature flags in your project
                      </CardDescription>
                    </div>
                    <Button variant="ghost" size="sm">
                      View All
                      <ChevronRight className="w-4 h-4 ml-1" />
                    </Button>
                  </div>
                </CardHeader>
                <CardContent>
                  <div className="space-y-3">
                    {[
                      { name: "new-onboarding-flow", enabled: true, percentage: 75 },
                      { name: "dark-mode-toggle", enabled: true, percentage: 100 },
                      { name: "beta-feature-x", enabled: false, percentage: 0 },
                      { name: "performance-improvement", enabled: true, percentage: 50 },
                    ].map((flag) => (
                      <div
                        key={flag.name}
                        className="flex items-center justify-between p-3 rounded-lg border"
                      >
                        <div className="flex items-center gap-3">
                          <Flag
                            className={`w-4 h-4 ${
                              flag.enabled ? "text-green-500" : "text-muted-foreground"
                            }`}
                          />
                          <div>
                            <p className="text-sm font-medium">{flag.name}</p>
                            <p className="text-xs text-muted-foreground">
                              {flag.percentage}% rollout
                            </p>
                          </div>
                        </div>
                        <Badge variant={flag.enabled ? "default" : "secondary"}>
                          {flag.enabled ? "Active" : "Inactive"}
                        </Badge>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <div className="flex items-center justify-between">
                    <div>
                      <CardTitle>Data Pipeline</CardTitle>
                      <CardDescription>
                        Recent pipeline runs and status
                      </CardDescription>
                    </div>
                    <Button variant="ghost" size="sm">
                      View All
                      <ChevronRight className="w-4 h-4 ml-1" />
                    </Button>
                  </div>
                </CardHeader>
                <CardContent>
                  <div className="space-y-3">
                    {[
                      { name: "Event Processing Pipeline", status: "Running", progress: 67 },
                      { name: "User Data Sync", status: "Completed", progress: 100 },
                      { name: "Analytics Aggregation", status: "Pending", progress: 0 },
                      { name: "Survey Data Export", status: "Failed", progress: 45 },
                    ].map((pipeline, index) => (
                      <div key={index} className="p-3 rounded-lg border">
                        <div className="flex items-center justify-between mb-2">
                          <p className="text-sm font-medium">{pipeline.name}</p>
                          <Badge
                            variant={
                              pipeline.status === "Running"
                                ? "default"
                                : pipeline.status === "Completed"
                                ? "secondary"
                                : pipeline.status === "Pending"
                                ? "outline"
                                : "destructive"
                            }
                          >
                            {pipeline.status}
                          </Badge>
                        </div>
                        <div className="w-full h-2 bg-muted rounded-full overflow-hidden">
                          <div
                            className={`h-full rounded-full transition-all ${
                              pipeline.status === "Failed" ? "bg-destructive" : "bg-primary"
                            }`}
                            style={{ width: `${pipeline.progress}%` }}
                          />
                        </div>
                        <p className="text-xs text-muted-foreground mt-1">
                          {pipeline.progress}% complete
                        </p>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
            </div>
          </div>
        </main>
      </div>
    </div>
  );
}
