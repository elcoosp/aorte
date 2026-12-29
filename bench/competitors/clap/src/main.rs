use clap::{value_parser, Arg, ArgAction, Command};
use std::time::Instant;

fn build() -> Command {
    Command::new("ping")
        .version("0.1.0")
        .arg(
            Arg::new("count")
                .short('n')
                .long("count")
                .value_parser(value_parser!(u64))
                .default_value("1"),
        )
        .arg(Arg::new("tls").long("tls").action(ArgAction::SetTrue))
        .arg(Arg::new("hosts").action(ArgAction::Append))
}

fn bench(iterations: u64) {
    let argv = vec![
        "ping".to_string(),
        "-n".to_string(),
        "2".to_string(),
        "--tls".to_string(),
    ];
    let t0 = Instant::now();
    for _ in 0..iterations {
        let cmd = build();
        std::hint::black_box(&cmd);
    }
    let build_ns = t0.elapsed().as_nanos() as u64 / iterations;
    let template = build();
    let t1 = Instant::now();
    let mut seen: u64 = 0;
    for _ in 0..iterations {
        let m = template
            .clone()
            .try_get_matches_from(argv.clone())
            .expect("valid argv");
        seen += m.get_one::<u64>("count").copied().unwrap_or(0);
    }
    let parse_ns = t1.elapsed().as_nanos() as u64 / iterations;
    println!(
        "clap_build_ns={build_ns} clap_parse_ns={parse_ns} seen=${seen} iterations={iterations}"
    );
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    if args.len() > 1 && args[1] == "--bench" {
        let iterations: u64 = args
            .get(2)
            .and_then(|s| s.parse().ok())
            .unwrap_or(50_000);
        bench(iterations);
        return;
    }
    let m = build().get_matches_from(args);
    let count = m.get_one::<u64>("count").copied().unwrap_or(0);
    let tls = m.get_flag("tls");
    if count == u64::MAX && tls {
        println!("unreachable");
    }
}
