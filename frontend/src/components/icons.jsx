import {
  ArrowRight,
  ArrowUp,
  BookOpen,
  Bookmark,
  Check,
  ChevronsLeft,
  ChevronsRight,
  CircleCheck,
  CircleHelp,
  ChevronDown,
  CloudUpload,
  Contrast,
  Clock,
  Database,
  FileText,
  FileUp,
  Headphones,
  House,
  Info,
  Keyboard,
  Languages,
  Menu,
  Mic,
  Moon,
  Palette,
  Pause,
  Play,
  Search,
  Settings,
  ShieldCheck,
  SkipBack,
  SkipForward,
  Sparkles,
  Square,
  Sun,
  Trash2,
  TriangleAlert,
  Upload,
  Volume2,
  X,
} from "lucide-react";

function Icon({ icon: IconComponent, label, className = "" }) {
  return (
    <IconComponent
      aria-hidden={label ? undefined : "true"}
      aria-label={label}
      className={`icon${className ? ` ${className}` : ""}`}
      focusable="false"
      size="1.25em"
      strokeWidth={2}
    />
  );
}

export function HomeIcon() {
  return <Icon icon={House} />;
}

export function UploadIcon() {
  return <Icon icon={Upload} />;
}

export function ReaderIcon() {
  return <Icon icon={BookOpen} />;
}

export function SpeakIcon() {
  return <Icon icon={Volume2} />;
}

export function SettingsIcon() {
  return <Icon icon={Settings} />;
}

export function HelpIcon() {
  return <Icon icon={CircleHelp} />;
}

export function ThemeIcon({ theme }) {
  const Theme = theme === "dark" ? Moon : theme === "contrast" ? Contrast : Sun;
  return <Icon icon={Theme} />;
}

export function MenuIcon({ open }) {
  return <Icon icon={open ? X : Menu} />;
}

export function PlayIcon() {
  return <Icon icon={Play} className="play-icon" />;
}

export function PauseIcon() {
  return <Icon icon={Pause} />;
}

export function PreviousIcon() {
  return <Icon icon={SkipBack} />;
}

export function NextIcon() {
  return <Icon icon={SkipForward} />;
}

export function PreviousSectionIcon() {
  return <Icon icon={ChevronsLeft} />;
}

export function NextSectionIcon() {
  return <Icon icon={ChevronsRight} />;
}

export function BookmarkIcon() {
  return <Icon icon={Bookmark} />;
}

export function SearchIcon() {
  return <Icon icon={Search} />;
}

export function VoiceIcon() {
  return <Icon icon={Mic} />;
}

export function EraseIcon() {
  return <Icon icon={Trash2} />;
}

export function FileIcon() {
  return <Icon icon={FileText} />;
}

export function CloudUploadIcon() {
  return <Icon icon={CloudUpload} />;
}

export function LanguageIcon() {
  return <Icon icon={Languages} />;
}

export function KeyboardIcon() {
  return <Icon icon={Keyboard} />;
}

export function PrivacyIcon() {
  return <Icon icon={ShieldCheck} />;
}

export function ClockIcon() {
  return <Icon icon={Clock} />;
}

export function SuccessIcon() {
  return <Icon icon={CircleCheck} />;
}

export function InfoIcon() {
  return <Icon icon={Info} />;
}

export function WarningIcon() {
  return <Icon icon={TriangleAlert} />;
}

export function BackToTopIcon() {
  return <Icon icon={ArrowUp} />;
}

export function ArrowLinkIcon() {
  return <Icon icon={ArrowRight} />;
}

export function StopIcon() {
  return <Icon icon={Square} />;
}

export function CheckIcon() {
  return <Icon icon={Check} />;
}

export function ChevronDownIcon() {
  return <Icon icon={ChevronDown} />;
}

export function PaletteIcon() {
  return <Icon icon={Palette} />;
}

export function DatabaseIcon() {
  return <Icon icon={Database} />;
}

export function FileUploadIcon() {
  return <Icon icon={FileUp} />;
}

export function SparklesIcon() {
  return <Icon icon={Sparkles} />;
}

export function HeadphonesIcon() {
  return <Icon icon={Headphones} />;
}

export function CloseIcon() {
  return <Icon icon={X} />;
}

export { Icon };

export function WaveMark() {
  return (
    <svg
      aria-hidden="true"
      className="logo-mark"
      viewBox="0 0 40 40"
      focusable="false"
    >
      <rect x="2" y="2" width="36" height="36" rx="9" fill="var(--accent)" />
      <path
        d="M7 21c4-8 7 8 11 0s7-8 11 0 5 5 6 1"
        fill="none"
        stroke="var(--on-accent)"
        strokeLinecap="round"
        strokeWidth="3"
      />
    </svg>
  );
}
