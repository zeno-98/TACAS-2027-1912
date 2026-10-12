use std::path::PathBuf;
use std::fs::{File, OpenOptions};
use std::io::{BufWriter, Write};
use serde_json::{Value, from_str, json};
use std::collections::HashMap;

mod compilation_user;
mod execution_user;
mod input_user;
mod parser_user;
mod type_analysis_user;

const VERSION: &'static str = env!("CARGO_PKG_VERSION");

fn main() {
    let result = start();
    match result {
        Ok(vec) => {
        },
        Err(_) => println!("Error occurred"),
    }
}

fn start() -> Result<Value, ()> {
    use input_user::Input;

    
    let args: Vec<String> = std::env::args().collect();

    let input_path = match args.get(1) {
        Some(s) => s.to_string(),
        None => String::from("../MultiFile/func.circom")
    };
    let output_path = match args.get(2) {
        Some(s) => s.to_string(),
        None => String::from("../MultiFile/ast.json")
    };

    let input = PathBuf::from(input_path);
    let link_libraries:Vec<PathBuf> = Vec::new();

    let user_input = Input {
        input_program: input,
        link_libraries
    };

    let json_vec = parser_user::parse_project(&user_input)?;


    
    let mut json_values: Vec<Value> = json_vec
        .into_iter()
        .map(|json_str| from_str(&json_str).expect("Invalid JSON"))
        .collect();

    
    let mut target_json = json_values.remove(0); 

    
    let target_array = target_json["definitions"].as_array_mut().expect("data should be an array");

    
    for json_value in json_values {
        if let Some(data_array) = json_value["definitions"].as_array() {
            
            for item in data_array {
                target_array.push(item.clone());
            }
        }
    }

    



    
    let file_path = output_path; 

    
    let mut file = File::create(file_path).expect("Unable to create file");

    
    serde_json::to_writer_pretty(&mut file, &target_json).expect("Unable to write data");

    Ok(target_json)
}
