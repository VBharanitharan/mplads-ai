import { Link } from "react-router-dom";
const Box = ({ t, children }: { t: string; children: any }) => <section className="card"><h2>{t}</h2><div className="space-y-2 text-slate-800">{children}</div></section>;
export default function About() {
  return (<div className="max-w-[1000px] mx-auto px-4 py-8 space-y-5"><div className="text-xs text-slate-500">Home › <b className="text-navy-900">About the scheme</b></div><h1>About the scheme and this portal</h1>
    <Box t="What the scheme supports"><p>The Members of Parliament Local Area Development Scheme supports local development works such as roads, drainage, schools, healthcare facilities, drinking-water infrastructure, street lighting and community infrastructure.</p>
      <p>The official workflow covers recommendation, sanction, execution, payment and monitoring. The official system for that workflow is eSAKSHI. <b>This prototype does not replace or connect to it.</b></p></Box>
    <Box t="What this portal shows"><p>For each work: its name, type, location, sanctioned amount, expenditure reported, physical progress, key dates and status, with a map and search.</p><p>Everything shown here is publicly disclosable information. The portal is <b>separate</b> from the officer system and cannot read internal review information.</p></Box>
    <Box t="What this portal never shows"><ul className="list-disc ml-6"><li>Internal alerts, risk scores or review priorities</li><li>Unverified concerns or investigation notes</li><li>Confidential evidence or personal information</li><li>Vendor or officer details</li></ul></Box>
    <Box t="About the data"><p>All figures here are <b>simulated</b> for demonstration. Illustrations are drawn representations, not photographs. Locations are rounded so they are approximate.</p></Box>
    <Box t="How the review system works (for context)"><p>Behind the scenes, authorised officers use a separate monitoring system that highlights unusual patterns and supports verification. A flag is only a prompt to look closer; it is never a finding of wrongdoing.</p><p><Link className="underline text-navy-700" to="/login">Officer login</Link></p></Box></div>);
}
