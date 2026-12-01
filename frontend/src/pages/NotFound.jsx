import { Link } from "react-router-dom";
import EmptyState from "../components/ui/EmptyState";
import usePageTitle from "../hooks/usePageTitle";
import { HelpIcon, HomeIcon, UploadIcon } from "../components/ui/icons";

function NotFound() {
  usePageTitle("Page not found");
  return (
    <EmptyState
      headingLevel={1}
      title="This page is not here"
      description="The address may be wrong, or the page may have moved."
      action={<Link className="btn" to="/"><HomeIcon /> Home</Link>}
      secondaryAction={<><Link className="btn-ghost" to="/upload"><UploadIcon /> Upload</Link><Link className="btn-ghost" to="/help"><HelpIcon /> Help</Link></>}
    />
  );
}

export default NotFound;
