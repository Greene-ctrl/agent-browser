mod executor;
mod server;

use anyhow::Result;
use clap::Parser;
use rmcp::{transport::stdio, ServiceExt};
use std::sync::Arc;

use server::AgentBrowserServer;

#[derive(Parser, Debug)]
#[command(author, version, about, long_about = None)]
struct Args {
    /// Transport to use (stdio or http)
    #[arg(short, long, default_value = "stdio")]
    transport: String,

    /// Port to listen on for HTTP transport
    #[arg(short, long, default_value = "3000")]
    port: u16,
}

#[tokio::main]
async fn main() -> Result<()> {
    // Verify agent-browser is available
    if !executor::check_agent_browser().await {
        eprintln!(
            "Warning: agent-browser CLI not found. \
             Install it with: cargo install agent-browser && agent-browser install"
        );
    }

    let args = Args::parse();
    let server = AgentBrowserServer::new();

    if args.transport == "stdio" {
        let service = server.serve(stdio()).await?;
        service.waiting().await?;
    } else if args.transport == "http" {
        use axum::Router;
        use rmcp::transport::streamable_http_server::session::local::LocalSessionManager;
        use tokio::net::TcpListener;

        let session_manager = Arc::new(LocalSessionManager {
            sessions: Default::default(),
            session_config: Default::default(),
        });

        let http_service = rmcp::transport::StreamableHttpService::new(
            || Ok(AgentBrowserServer::new()),
            session_manager,
            Default::default(),
        );

        // The axum router forwards all paths to the StreamableHttpService
        // and let rmcp handle the MCP routing (e.g. GET /sse, POST /message).
        // Since axum::routing::any_service takes a MakeService or Service, we pass it.
        let app = Router::new().fallback_service(http_service);

        let addr = format!("127.0.0.1:{}", args.port);
        let listener = TcpListener::bind(&addr).await?;
        println!("Server running on http://{}", addr);

        axum::serve(listener, app).await?;
    } else {
        eprintln!("Invalid transport: {}", args.transport);
        std::process::exit(1);
    }

    // Clean up browser daemon on shutdown
    executor::close_browser().await;

    Ok(())
}
